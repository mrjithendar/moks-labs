"""What Istio does with the article's Gateway and routes, from the missing CRDs to a request through the gateway.

Istio's own controller (pilot-discovery) and gateway proxy (pilot-agent with Envoy) run as local programs against a small
Kubernetes (cluster.py). There are no nodes, so this test does a node's part: it writes the Pod that Istio's Deployment asks
for, starts that Pod's program with its arguments and settings, and lists its address behind the Service.

"article": the article states it. "open": the article leaves it open, and this run answers it. "differs": this run
contradicts the article.
"""
import http.server
import json
import re
import socket
import sys
import threading
import time

from cluster import Cluster, Refused, check, finish, free_port, show, until

GATEWAYS = "/apis/gateway.networking.k8s.io/v1"
EDGE = "/namespaces/istio-ingress"
# The article's files, word for word.
MAIN = """apiVersion: v1
kind: Namespace
metadata:
  name: istio-ingress
---
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: gateway
  namespace: istio-ingress
spec:
  gatewayClassName: istio
  listeners:
    - name: default
      hostname: "*.example.com"
      port: 80
      protocol: HTTP
      allowedRoutes:
        namespaces:
          from: All
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: http
  namespace: default
spec:
  parentRefs:
    - name: gateway
      namespace: istio-ingress
  hostnames:
    - httpbin.example.com
  rules:
    - matches:
        - path:
            type: PathPrefix
            value: /get
      backendRefs:
        - name: httpbin
          port: 8000
"""
SECOND = """apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: http
  namespace: default
spec:
  parentRefs:
    - name: gateway
      namespace: istio-ingress
  hostnames:
    - httpbin.example.com
  rules:
    - matches:
        - path:
            type: PathPrefix
            value: /get
        - path:
            type: PathPrefix
            value: /headers
      filters:
        - type: RequestHeaderModifier
          requestHeaderModifier:
            add:
              - name: my-added-header
                value: added-value
      backendRefs:
        - name: httpbin
          port: 8000
"""
MESH = """apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: mesh
  namespace: default
spec:
  parentRefs:
    - group: ""
      kind: Service
      name: example
  rules:
    - filters:
        - type: RequestHeaderModifier
          requestHeaderModifier:
            add:
              - name: my-added-header
                value: added-value
      backendRefs:
        - name: example
          port: 80
"""


def own_address():
    """This machine's address: Kubernetes takes no 127.0.0.1 behind a Service. Nothing is sent."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("192.0.2.1", 9))
        return s.getsockname()[0]


class Httpbin(http.server.BaseHTTPRequestHandler):
    """Stands in for the httpbin sample: it answers every path with the headers that arrived."""

    def do_GET(self):
        text = json.dumps({k.lower(): v for k, v in self.headers.items()}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(text)))
        self.end_headers()
        if self.command == "GET":
            self.wfile.write(text)

    do_HEAD = do_GET

    def log_message(self, *_):
        pass


def conditions(status):
    return {c["type"]: (c["status"], c["reason"]) for c in status.get("conditions", [])}


def gateway(k, name="gateway"):
    return k("GET", f"{GATEWAYS}{EDGE}/gateways/{name}").get("status", {})


def route(k, name, namespace="default"):
    """What the route's parent says about it: Accepted and ResolvedRefs, or nothing yet."""
    parents = k("GET", f"{GATEWAYS}/namespaces/{namespace}/httproutes/{name}").get("status", {}).get("parents", [])
    return conditions(parents[0]) if parents else {}


def found(k, path):
    try:
        return k("GET", path)
    except Refused:
        return None


def edge(k, kind, name="gateway-istio"):
    group = {"deployments": "/apis/apps/v1", "services": "/api/v1", "horizontalpodautoscalers": "/apis/autoscaling/v2", "poddisruptionbudgets": "/apis/policy/v1"}[kind]
    return found(k, f"{group}{EDGE}/{kind}/{name}")


def merge(k, path, change):
    return k("PATCH", path, change, "application/merge-patch+json")


def slice_of(service, namespace, address, port, name):
    return {"apiVersion": "discovery.k8s.io/v1", "kind": "EndpointSlice", "metadata": {"name": f"{service}-lab", "namespace": namespace, "labels": {"kubernetes.io/service-name": service}},
            "addressType": "IPv4", "ports": [{"name": name, "port": port, "protocol": "TCP"}], "endpoints": [{"addresses": [address], "conditions": {"ready": True}}]}


def crds(k):
    print("\nThe CRDs", flush=True)
    listed = ("kubectl", "api-resources", "--api-group=gateway.networking.k8s.io")
    code, out = k.command(*listed)
    check("article", "without the CRDs, kubectl api-resources prints only the header row", code == 0 and len(out.splitlines()) == 1 and out.startswith("NAME"), out)
    code, out = k.command("kubectl", "apply", "-f", "-", given=MAIN)
    check("article", "and kubectl apply fails, because the kinds are unknown", code != 0 and 'no matches for kind "Gateway"' in out, out)
    show("The error:", *[line for line in out.splitlines() if "Gateway" in line][:1])
    k.install("gateway-api.yaml")
    _, out = k.command(*listed)
    kinds = [line.split()[-1] for line in out.splitlines()[1:]]
    version = k("GET", "/apis/apiextensions.k8s.io/v1/customresourcedefinitions/gateways.gateway.networking.k8s.io")["metadata"]["annotations"]["gateway.networking.k8s.io/bundle-version"]
    check("article", "with them it lists the kinds, GatewayClass, Gateway, HTTPRoute and GRPCRoute among them", {"GatewayClass", "Gateway", "HTTPRoute", "GRPCRoute"} <= set(kinds), kinds)
    show(f"Gateway API {version}, standard channel:", ", ".join(kinds))
    names = {"the Gateway and the HTTPRoute": MAIN, "the route with the added header": SECOND, "the mesh route": MESH}
    k.apply(MAIN.split("---")[0])
    answers = {n: k.command("kubectl", "apply", "--dry-run=server", "--validate=strict", "-f", "-", given=text) for n, text in names.items()}
    check("article", "the article's three files are accepted, with no unknown field", not any(code for code, _ in answers.values()), answers)
    code, out = k.command("kubectl", "apply", "--dry-run=server", "--validate=strict", "-f", "-", given=SECOND.replace("      filters:", "      retry: {attempts: 2}\n      filters:"))
    check("article", "retries in an HTTPRoute aren't in the standard channel", code != 0 and "retry" in out, out)
    code, out = k.command("kubectl", "apply", "--dry-run=server", "-f", "-", given=MAIN.split("---")[1].replace("  gatewayClassName: istio\n", ""))
    check("article", "a Gateway without a gatewayClassName is refused", code != 0 and "gatewayClassName" in out, out)


def start_istio(k):
    print("\nIstio without a default gateway", flush=True)
    written = {}
    for profile in ("minimal", "default"):
        code, written[profile] = k.command("istioctl", "manifest", "generate", "--set", f"profile={profile}")
        if code:
            sys.exit(f"istioctl: {written[profile][-1500:]}")
    k.apply("apiVersion: v1\nkind: Namespace\nmetadata: {name: istio-system}\n")
    k.apply(written["minimal"])
    installed = [d["metadata"]["name"] for d in k("GET", "/apis/apps/v1/namespaces/istio-system/deployments")["items"]]
    check("article", "the minimal profile installs istiod only; the default one brings istio-ingressgateway", installed == ["istiod"] and "name: istio-ingressgateway" in written["default"] and "name: istio-ingressgateway" not in written["minimal"], installed)
    # No Service leads to a local program here, so Istio's own check of its resources can't be asked.
    for kind, name in (("validating", "istio-validator-istio-system"), ("mutating", "istio-sidecar-injector")):
        k("DELETE", f"/apis/admissionregistration.k8s.io/v1/{kind}webhookconfigurations/{name}")

    # istiod as its Deployment describes it, but on ports of 127.0.0.1.
    pod = k("GET", "/apis/apps/v1/namespaces/istio-system/deployments/istiod")["spec"]["template"]
    pod["metadata"] |= {"name": "istiod-lab", "namespace": "istio-system"}
    folder = k.home / "istiod"
    token(k, folder, "istiod", "istio-system")
    k.xds = free_port()
    k.start("pilot-discovery", *pod["spec"]["containers"][0]["args"], f"--kubeconfig={k.home / 'kubeconfig'}", f"--monitoringAddr=127.0.0.1:{free_port()}", f"--httpAddr=127.0.0.1:{free_port()}",
            "--httpsAddr=", "--grpcAddr=", f"--secureGRPCAddr=127.0.0.1:{k.xds}", env=environment(pod) | {"KUBECONFIG": str(k.home / "kubeconfig"), "ISTIOD_CUSTOM_HOST": "localhost"}, folder=folder)
    made = until(lambda: found(k, f"{GATEWAYS}/gatewayclasses/istio"), seconds=60)
    k.running()
    if not made:
        sys.exit(f"istiod does not start: {k.log('pilot-discovery')[-1500:]}")
    _, version = k.command("istioctl", "version", "--remote=false")
    print(f"        Istio {version.split()[-1]}: istiod runs as a local program.")
    check("open", "nobody has to write the GatewayClass istio: istiod makes it", made["spec"]["controllerName"] == "istio.io/gateway-controller", made)


def environment(pod, address=""):
    """The settings of a Pod's first container, with the fields that a kubelet would fill in."""
    fields = {"metadata.name": pod["metadata"]["name"], "metadata.namespace": pod["metadata"]["namespace"], "spec.serviceAccountName": pod["spec"].get("serviceAccountName", ""),
              "spec.nodeName": "lab", "status.podIP": address, "status.hostIP": address}
    out = {}
    for e in pod["spec"]["containers"][0].get("env", []):
        if "fieldRef" in e.get("valueFrom", {}):
            out[e["name"]] = fields[e["valueFrom"]["fieldRef"]["fieldPath"]]
        elif "valueFrom" not in e:
            out[e["name"]] = e.get("value", "")
    return out


def token(k, folder, account, namespace):
    """The token that a kubelet would put into the Pod."""
    place = folder / "var/run/secrets/tokens"
    place.mkdir(parents=True)
    answer = k("POST", f"/api/v1/namespaces/{namespace}/serviceaccounts/{account}/token", {"apiVersion": "authentication.k8s.io/v1", "kind": "TokenRequest", "spec": {"audiences": ["istio-ca"]}})
    (place / "istio-token").write_text(answer["status"]["token"])


def objects(k):
    print("\nThe Gateway and what Istio makes of it", flush=True)
    code, out = k.command("kubectl", "apply", "-f", "-", given=MAIN)
    check("article", "the article's file is applied", code == 0, out)
    deployment = until(lambda: edge(k, "deployments"))
    service = until(lambda: edge(k, "services"))
    label = "gateway.networking.k8s.io/gateway-name"
    check("article", "Istio makes a Deployment and a Service named gateway-istio, both with the label gateway-name: gateway",
          deployment and service and deployment["metadata"]["labels"].get(label) == service["metadata"]["labels"].get(label) == "gateway", (deployment, service))
    until(lambda: conditions(gateway(k)).get("Programmed"))
    s = gateway(k)
    check("article", "without an address the Gateway isn't PROGRAMMED, and its conditions say why", conditions(s)["Accepted"][0] == "True" and conditions(s)["Programmed"][0] == "False" and not s.get("addresses"), s)
    show("Programmed is False:", *(f"{c['reason']}: {c['message']}" for c in s["conditions"] if c["type"] == "Programmed"))
    check("open", "kubectl get gateway means the Gateway API's kind, though Istio has a Gateway of its own", "gateway.networking.k8s.io" not in (out := k.command("kubectl", "get", "gateway", "-n", "istio-ingress")[1]) and "PROGRAMMED" in out, out)
    check("article", "no HorizontalPodAutoscaler and no PodDisruptionBudget is there by default", not edge(k, "horizontalpodautoscalers") and not edge(k, "poddisruptionbudgets"))
    k.command("kubectl", "annotate", "gateway", "gateway", "networking.istio.io/service-type=ClusterIP", "-n", "istio-ingress")
    kind = until(lambda: edge(k, "services")["spec"]["type"], "ClusterIP")
    check("article", "the annotation networking.istio.io/service-type=ClusterIP turns the LoadBalancer Service into a ClusterIP one", service["spec"]["type"] == "LoadBalancer" and kind == "ClusterIP", (service["spec"]["type"], kind))

    print("\nWhich routes attach", flush=True)
    until(lambda: route(k, "http").get("Accepted"))
    check("article", "the route in default attaches to the Gateway in istio-ingress, because of from: All", route(k, "http")["Accepted"][0] == "True" and until(lambda: gateway(k)["listeners"][0]["attachedRoutes"], 1) == 1, route(k, "http"))
    closed = MAIN.split("---")[1].replace("name: gateway\n", "name: closed\n").replace("      allowedRoutes:\n        namespaces:\n          from: All\n", "")
    k.apply(closed)
    for name, namespace in (("outside", "default"), ("inside", "istio-ingress")):
        k.apply(MAIN.split("---")[2].replace("name: http\n", f"name: {name}\n").replace("namespace: default", f"namespace: {namespace}").replace("name: gateway\n", "name: closed\n"))
    outside, inside = (until(lambda n=n, ns=ns: route(k, n, ns)) for n, ns in (("outside", "default"), ("inside", "istio-ingress")))
    check("article", "without allowedRoutes, a route in another namespace isn't accepted, and one in the Gateway's own is", outside["Accepted"][0] == "False" and inside["Accepted"][0] == "True", (outside, inside))
    show("The refused route's status:", f"Accepted: {outside['Accepted'][0]}, {outside['Accepted'][1]}")
    k.apply(MAIN.split("---")[1].replace("name: gateway\n", "name: other-class\n").replace("gatewayClassName: istio", "gatewayClassName: nobody"))
    time.sleep(2)
    check("article", "a Gateway whose class no controller owns gets no Deployment and stays unaccepted", conditions(gateway(k, "other-class")).get("Accepted", ("Unknown",))[0] == "Unknown" and not edge(k, "deployments", "other-class-nobody"), gateway(k, "other-class"))
    k.apply("apiVersion: v1\nkind: Service\nmetadata: {name: example, namespace: default}\nspec: {ports: [{name: http, port: 80}]}\n")
    k.apply(MESH)
    mesh = until(lambda: route(k, "mesh"))
    check("article", "a route whose parent is a Service is accepted too", mesh and mesh["Accepted"][0] == "True", mesh)


def own_settings(k):
    print("\nChanging what Istio makes", flush=True)
    k.port = free_port()
    # targetPort: the gateway runs as an ordinary program here, which may not listen on port 80.
    k.apply({"apiVersion": "v1", "kind": "ConfigMap", "metadata": {"name": "gateway-options", "namespace": "istio-ingress"}, "data": {
        "service": json.dumps({"spec": {"ports": [{"port": 80, "targetPort": k.port}]}}), "deployment": json.dumps({"spec": {"replicas": 3}}),
        "horizontalPodAutoscaler": json.dumps({"spec": {"minReplicas": 2, "maxReplicas": 4}}), "podDisruptionBudget": json.dumps({"spec": {"minAvailable": 1}})}})
    merge(k, f"{GATEWAYS}{EDGE}/gateways/gateway", {"spec": {"infrastructure": {"labels": {"team": "lab"}, "parametersRef": {"group": "", "kind": "ConfigMap", "name": "gateway-options"}}}})
    until(lambda: edge(k, "poddisruptionbudgets") and edge(k, "horizontalpodautoscalers"))
    scaler, budget = edge(k, "horizontalpodautoscalers"), edge(k, "poddisruptionbudgets")
    ports = until(lambda: [p["targetPort"] for p in edge(k, "services")["spec"]["ports"] if p["port"] == 80], [k.port])
    deployment = edge(k, "deployments")
    check("article", "the ConfigMap's keys change the Service and the Deployment", ports == [k.port] and deployment["spec"]["replicas"] == 3, (ports, deployment["spec"]["replicas"]))
    check("article", "with their keys, the HorizontalPodAutoscaler and the PodDisruptionBudget are there", scaler and budget, (scaler, budget))
    check("article", "the autoscaler points at the Deployment gateway-istio, not at the Gateway", scaler and (scaler["spec"]["scaleTargetRef"]["kind"], scaler["spec"]["scaleTargetRef"]["name"]) == ("Deployment", "gateway-istio"), scaler)
    check("article", "infrastructure.labels go to what Istio makes", deployment["metadata"]["labels"].get("team") == "lab" and edge(k, "services")["metadata"]["labels"].get("team") == "lab", deployment["metadata"])
    k.apply({"apiVersion": "v1", "kind": "ConfigMap", "metadata": {"name": "class-options", "namespace": "istio-system", "labels": {"gateway.istio.io/defaults-for-class": "istio"}},
             "data": {"deployment": json.dumps({"spec": {"replicas": 5}})}})
    other = until(lambda: edge(k, "deployments", "closed-istio")["spec"].get("replicas"), 5)
    check("article", "settings for the whole class reach a Gateway without its own, and a Gateway's own win", other == 5 and edge(k, "deployments")["spec"]["replicas"] == 3, (other, edge(k, "deployments")["spec"]["replicas"]))


def run_gateway(k):
    """The node's part: the Pod, its program, and its address behind the Service."""
    address = own_address()
    pod = edge(k, "deployments")["spec"]["template"]
    pod |= {"apiVersion": "v1", "kind": "Pod"}
    pod["metadata"] |= {"name": "gateway-istio-lab", "namespace": "istio-ingress"}
    pod["spec"]["nodeName"] = "lab"
    k("POST", f"/api/v1{EDGE}/pods", pod)
    k("PATCH", f"/api/v1{EDGE}/pods/gateway-istio-lab/status", {"status": {"phase": "Running", "podIP": address, "podIPs": [{"ip": address}], "conditions": [{"type": "Ready", "status": "True"}]}}, "application/merge-patch+json")

    folder = k.home / "gateway"
    token(k, folder, pod["spec"]["serviceAccountName"], "istio-ingress")
    (folder / "etc/istio/pod").mkdir(parents=True)
    (folder / "etc/istio/pod/labels").write_text("".join(f'{n}="{v}"\n' for n, v in pod["metadata"]["labels"].items()))
    (folder / "root.pem").write_text(until(lambda: found(k, f"/api/v1{EDGE}/configmaps/istio-ca-root-cert"))["data"]["root-cert.pem"])
    env = environment(pod, address)
    env["PROXY_CONFIG"] = json.dumps(json.loads(env["PROXY_CONFIG"]) | {"discoveryAddress": f"localhost:{k.xds}", "binaryPath": str(k.tools / "bin/envoy"), "configPath": "./etc/istio/proxy",
                                                                       "proxyBootstrapTemplatePath": str(k.tools / "istio/envoy_bootstrap_tmpl.json"), "concurrency": 1, "proxyAdminPort": free_port(), "statusPort": free_port()})
    env |= {"ENVOY_STATUS_PORT": str(free_port()), "ENVOY_PROMETHEUS_PORT": str(free_port()), "CA_ADDR": f"localhost:{k.xds}", "XDS_ROOT_CA": str(folder / "root.pem"), "CA_ROOT_CA": str(folder / "root.pem")}
    args = [a.replace("$(POD_NAMESPACE)", "istio-ingress") for a in pod["spec"]["containers"][0]["args"]]

    server = http.server.ThreadingHTTPServer((address, 0), Httpbin)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    k.apply("apiVersion: v1\nkind: Service\nmetadata: {name: httpbin, namespace: default}\nspec: {ports: [{name: http, port: 8000, targetPort: 80}]}\n")
    k("POST", "/apis/discovery.k8s.io/v1/namespaces/default/endpointslices", slice_of("httpbin", "default", address, server.server_port, "http"))
    k.start("pilot-agent", *args, env=env, folder=folder)
    k("POST", f"/apis/discovery.k8s.io/v1{EDGE}/endpointslices", slice_of("gateway-istio", "istio-ingress", address, k.port, "default"))


def traffic(k):
    print("\nRequests through the gateway", flush=True)
    run_gateway(k)

    def curl(path, *more, host="httpbin.example.com"):
        """The article's curl command, at the port where the gateway listens here."""
        return k.command("curl", "-s", "-m", "10", "--noproxy", "*", *more, f"-HHost:{host}", f"http://127.0.0.1:{k.port}{path}")[1]

    def status(path, **more):
        found = re.match(r"HTTP/1.1 (\d+)", curl(path, "-I", **more))
        return int(found[1]) if found else None
    if until(lambda: status("/get"), 200, 60) != 200:
        k.running()
        sys.exit(f"No request gets through the gateway:\n{k.log('pilot-agent')[-1500:]}")
    code, out = k.command("kubectl", "wait", "-n", "istio-ingress", "--for=condition=programmed", "gateways.gateway.networking.k8s.io", "gateway", "--timeout=20s")
    check("article", "with a gateway behind the Service, the Gateway is PROGRAMMED and has an address", code == 0 and gateway(k).get("addresses"), (out, gateway(k)))
    show("Its address, for a ClusterIP Service:", gateway(k)["addresses"][0]["value"])
    first = curl("/get", "-I")
    check("article", "/get answers HTTP/1.1 200 OK with server: istio-envoy", first.startswith("HTTP/1.1 200 OK") and "server: istio-envoy" in first, first)
    show("The article's curl command prints:", *first.splitlines())
    check("article", "/headers answers 404, because the route only has /get", status("/headers") == 404, status("/headers"))
    check("article", "another Host answers 404 for the same path", status("/get", host="other.example.com") == 404 and status("/get", host="localhost") == 404)
    check("open", "PathPrefix /get takes /get/more and not /getaway", (status("/get/more"), status("/getaway")) == (200, 404), (status("/get/more"), status("/getaway")))
    check("open", "the added header isn't there yet", "my-added-header" not in curl("/get"), curl("/get"))
    k.command("kubectl", "apply", "-f", "-", given=SECOND)
    until(lambda: status("/headers"), 200)
    seen = [json.loads(curl(p) or "{}").get("my-added-header") for p in ("/get", "/headers")] if status("/headers") == 200 else []
    check("article", "with the second file /headers answers 200, and both paths arrive with my-added-header", seen == ["added-value"] * 2, seen)


with Cluster("bin/istioctl", "bin/pilot-discovery", "bin/pilot-agent", "bin/envoy", "istio/envoy_bootstrap_tmpl.json", "crds/gateway-api.yaml") as k:
    for part in (crds, start_istio, objects, own_settings, traffic):
        part(k)
    k.running()
finish("a real cluster, load balancer or DNS; traffic between Services, so for the mesh route only that it is accepted; sidecars and ambient mode; Bookinfo; a gateway that",
       "you deploy yourself; Cilium and Traefik. The gateway listened on a free port instead of 80, and a small server stood in for httpbin.")

# Gateway API with Istio: what the Gateway and its routes make, and requests through the gateway

**30 checks passed** in run 2.

| | |
| --- | --- |
| Article | [Gateway API and Istio: How They Fit Together on Kubernetes](https://jithendar.com/blog/gateway-api-and-istio-how-they-fit-together-on-kubernetes) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/0c2e8758656d/gateway-api-istio) |
| Finished | 2026-12-26 04:29:48 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 45.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
Downloaded for this run, each against a fixed SHA-256, and removed at its end: etcd, kube-apiserver, istioctl, pilot-discovery, pilot-agent, envoy, envoy_bootstrap_tmpl.json, gateway-api.yaml.
Kubernetes v1.37.4: an API server and its store on this machine, without nodes or containers.

The CRDs
ok      article  without the CRDs, kubectl api-resources prints only the header row
ok      article  and kubectl apply fails, because the kinds are unknown
        The error:
        | resource mapping not found for name: "gateway" namespace: "istio-ingress" from "STDIN": no matches for kind "Gateway" in version "gateway.networking.k8s.io/v1"
ok      article  with them it lists the kinds, GatewayClass, Gateway, HTTPRoute and GRPCRoute among them
        Gateway API v1.6.1, standard channel:
        | BackendTLSPolicy, GatewayClass, Gateway, GRPCRoute, HTTPRoute, ListenerSet, ReferenceGrant, TCPRoute, TLSRoute, UDPRoute
ok      article  the article's three files are accepted, with no unknown field
ok      article  retries in an HTTPRoute aren't in the standard channel
ok      article  a Gateway without a gatewayClassName is refused

Istio without a default gateway
ok      article  the minimal profile installs istiod only; the default one brings istio-ingressgateway
        Istio 1.32.2: istiod runs as a local program.
ok      open     nobody has to write the GatewayClass istio: istiod makes it

The Gateway and what Istio makes of it
ok      article  the article's file is applied
ok      article  Istio makes a Deployment and a Service named gateway-istio, both with the label gateway-name: gateway
ok      article  without an address the Gateway isn't PROGRAMMED, and its conditions say why
        Programmed is False:
        | AddressNotUsable: Failed to assign to any requested addresses: hostname "<cluster-service>" not found
ok      open     kubectl get gateway means the Gateway API's kind, though Istio has a Gateway of its own
ok      article  no HorizontalPodAutoscaler and no PodDisruptionBudget is there by default
ok      article  the annotation networking.istio.io/service-type=ClusterIP turns the LoadBalancer Service into a ClusterIP one

Which routes attach
ok      article  the route in default attaches to the Gateway in istio-ingress, because of from: All
ok      article  without allowedRoutes, a route in another namespace isn't accepted, and one in the Gateway's own is
        The refused route's status:
        | Accepted: False, NotAllowedByListeners
ok      article  a Gateway whose class no controller owns gets no Deployment and stays unaccepted
ok      article  a route whose parent is a Service is accepted too

Changing what Istio makes
ok      article  the ConfigMap's keys change the Service and the Deployment
ok      article  with their keys, the HorizontalPodAutoscaler and the PodDisruptionBudget are there
ok      article  the autoscaler points at the Deployment gateway-istio, not at the Gateway
ok      article  infrastructure.labels go to what Istio makes
ok      article  settings for the whole class reach a Gateway without its own, and a Gateway's own win

Requests through the gateway
ok      article  with a gateway behind the Service, the Gateway is PROGRAMMED and has an address
        Its address, for a ClusterIP Service:
        | <cluster-service>
ok      article  /get answers HTTP/1.1 200 OK with server: istio-envoy
        The article's curl command prints:
        | HTTP/1.1 200 OK
        | server: istio-envoy
        | date: Sat, 26 Dec 2026 04:29:43 GMT
        | content-length: 920
        | x-envoy-upstream-service-time: 2
ok      article  /headers answers 404, because the route only has /get
ok      article  another Host answers 404 for the same path
ok      open     PathPrefix /get takes /get/more and not /getaway
ok      open     the added header isn't there yet
ok      article  with the second file /headers answers 200, and both paths arrive with my-added-header

Not tested: a real cluster, load balancer or DNS; traffic between Services, so for the mesh route only that it is accepted; sidecars and ambient mode; Bookinfo; a gateway that you deploy yourself; Cilium and Traefik. The gateway listened on a free port instead of 80, and a small server stood in for httpbin.
Every check is as expected.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.

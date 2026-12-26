# Gateway API with Istio

Applies the article's Gateway and routes, word for word, to a small Kubernetes with Istio's own controller, and sends requests
through Istio's own gateway proxy. It starts before the CRDs are there, so the first error is in it too.

**This is not a cluster.** There are no nodes and no containers. `istioctl` writes what the minimal profile installs, and
istiod runs from that as a local program. It makes the Deployment and the Service for the Gateway, as in a cluster. Then the
test does a node's part: it writes the Pod that the Deployment asks for, starts that Pod's program (`pilot-agent` with Envoy)
with its arguments and settings, and lists its address behind the Service.

Two things are different from the article. The gateway listens on a free port, because an ordinary program may not take port 80,
and that is set through the article's own `parametersRef`. A small server that returns the headers it got stands in for httpbin.

**Not** tested: a real cluster, load balancer or DNS; traffic between Services (the mesh route is only accepted); sidecars and
ambient mode; Bookinfo; a gateway you deploy yourself; Cilium and Traefik.

Run it with `python3 test.py`. It needs `kubectl`, `openssl` and `curl`. It downloads Kubernetes v1.37.4, etcd v3.6.7, Istio 1.32.2
and Gateway API v1.6.1 into a temporary folder (`programs.py`) and
removes them at the end, so nothing stays installed.

What it printed on December 26, 2026, on a GitHub machine in the lab desktop's own image: [the report](results/report-2026-12-26.txt).

# vLLM on Kubernetes: manifest consistency, node label, escaped GPU path and PromQL queries

**17 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Serving models with vLLM on Kubernetes: GPUs and probes](https://jithendar.com/blog/serving-models-with-vllm-a-practical-guide-1abf) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/c8adca39edf5/articles/serving-models-with-vllm-a-practical-guide-1abf) |
| Finished | 2026-12-26 06:44:42 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
Client Version: v1.37.2
Kustomize Version: v5.8.1
promtool, version 3.17.0 (branch: HEAD, revision: 09044a3c117f4690a75518ae0ef591a9c7181939)
python 3.12.3
ok     kubectl label ... accelerator=example-gpu-x100 sets that label on the node
ok     the escaped-dot path .status.allocatable.nvidia\.com/gpu gives the allocatable GPU count (4) for a GPU node
ok     a node that does not report the resource gives no value for that path
ok     the rendered manifest is read as a Deployment and a Service
ok     the GPU appears only under limits (limits nvidia.com/gpu = 1, no requests entry)
ok     startup budget failureThreshold x periodSeconds = 30 x 10 = 300 seconds
ok     all three probes use the named port http
ok     the container port is named http and carries the number
ok     all three probes use the same health path
ok     the liveness probe has failureThreshold 1
ok     Deployment selector matches the pod labels
ok     Service selector matches the pod labels
ok     Service targetPort refers to the container port name http
ok     nodeSelector uses the same accelerator label as the kubectl label example
ok     args is the JSON array substituted in
ok     query 1 gives the non-ok share for provider vllm only (2 of 10 calls = 0.2, other provider ignored)
ok     query 2 gives seconds since the last usable answer (900 - 540 = 360) for provider vllm
failures: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.

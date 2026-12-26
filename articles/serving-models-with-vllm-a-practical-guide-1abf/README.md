# vLLM on Kubernetes: manifest consistency, node label, escaped GPU path and PromQL queries

Compares the commands and code of one article with what it says about them:

- kubectl label with accelerator=example-gpu-x100 sets that label on a node
- The escaped-dot path .status.allocatable.nvidia\.com/gpu reads the allocatable GPU count, and gives nothing for a node without it
- The GPU is set only under limits, with no requests entry
- failureThreshold 30 x periodSeconds 10 gives a 300 second startup budget
- The probes use the named port http and the container port is named http
- The Service targetPort and selectors match the pod's port name and labels
- The liveness probe has failureThreshold 1
- The nodeSelector matches the label from the kubectl label example
- The unusable-share query returns the right ratio for provider vllm only
- The seconds-since-last-usable-answer query returns the right age

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.

# Rollout availability, PDB unhealthy-pod eviction during node drains, and StatefulSet volume retention, on an emulated Kubernetes

**7 checks passed** in run 6.

| | |
| --- | --- |
| Article | [Shared MCP Memory for Coding Agents on Kubernetes: Replicas, Leases and Guardrails](https://jithendar.com/blog/shared-mcp-memory-coding-agents-kubernetes) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/cd10f4d9e1db/emulated/shared-mcp-memory-coding-agents-kubernetes) |
| Finished | 2027-01-01 16:53:18 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 95.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 steps.py
Downloaded for this run, each against a fixed SHA-256, and removed at its end: etcd, kube-apiserver, kube-controller-manager, kube-scheduler, kwok, stages.yaml.
Kubernetes v1.37.4: an API server and its store on this machine, without nodes or containers.
Emulated nodes (KWOK v0.8.0): worker-1, worker-2. The control plane is real; nothing runs inside a pod.
        $ kubectl apply -f web.yaml
        | deployment.apps/mcp-web created
        | service/mcp-memory created
        deploy the web replicas and their Service
        $ kubectl wait --for=condition=available deployment/mcp-web --timeout=90s
        | deployment.apps/mcp-web condition met
        the web replicas become ready
        $ kubectl get pods -l tier=web -o 'jsonpath={.items[0].metadata.name}'
        | <pod>
        remember one ready pod of the old generation
        $ kubectl patch deployment mcp-web --type=strategic -p '{"spec":{"template":{"metadata":{"annotations":{"lab.example.com/outcome":"never-ready"}},"spec":{"containers":[{"name":"web","image":"registry.example/mcp-memory:v2"}]}}}}'
        | deployment.apps/mcp-web patched
        start a rollout whose new pod never passes readiness
        $ kubectl get deployment mcp-web -o 'jsonpath={.status.replicas}/{.status.updatedReplicas}/{.status.readyReplicas}/{.status.availableReplicas}'
        | 3/1/2/2
ok      article  with maxUnavailable 0 and maxSurge 1 old pods stay up until the replacement passes readiness, so both old pods remain ready and available while the new pod is not
        $ kubectl get endpoints mcp-memory -o 'jsonpath={.subsets[0].addresses[*].targetRef.name}'
        | <pod> mcp-web-66b5cc44fb-9dvrsWarning: v1 Endpoints is deprecated in v1.33+; use discovery.k8s.io/v1 EndpointSlice
ok      article  the Service never loses its ready endpoints during the stalled rollout
        $ kubectl delete deployment mcp-web
        | deployment.apps "mcp-web" deleted from default namespace
        remove the web deployment for the drain tests
        $ kubectl get pods -l tier=web -o 'jsonpath={.items}'
        | []
        wait for the old web pods to be gone
        $ kubectl apply -f drain.yaml
        | deployment.apps/stuck-web created
        deploy one never-ready web pod pinned to worker-1
        $ kubectl get pods -l tier=stuck -o 'jsonpath={.items[*].metadata.name}'
        | <pod>
        the never-ready pod exists on the cluster
        $ kubectl get pods -l tier=stuck -o 'jsonpath={.items[*].status.phase}'
        | Running
        that pod is running, because a drain always evicts a pod that is still pending
        $ kubectl apply -f pdb-default.yaml
        | poddisruptionbudget.policy/mcp-memory created
        apply the article's PodDisruptionBudget without unhealthyPodEvictionPolicy, as when no policy is specified
        $ kubectl get pdb mcp-memory -o 'jsonpath={.status.disruptionsAllowed}/{.status.currentHealthy}/{.status.expectedPods}'
        | 0/0/1
ok      article  with no policy specified the behaviour corresponds to IfHealthyBudget, and with its only pod unhealthy the budget allows no disruption
        $ kubectl drain worker-1 --ignore-daemonsets --delete-emptydir-data --timeout=45s
        | node/worker-1 cordoned
        | evicting pod default/<pod>
        | evicting pod default/<pod>
        | evicting pod default/<pod>
        | evicting pod default/<pod>
        | evicting pod default/<pod>
        | evicting pod default/<pod>
        | evicting pod default/<pod>
        | evicting pod default/<pod>
        | evicting pod default/<pod>
        | evicting pod default/<pod>
        | error when evicting pods/"<pod>" -n "default" (will retry after 5s): Cannot evict pod as it would violate the pod's disruption budget.
        | error when evicting pods/"<pod>" -n "default" (will retry after 5s): Cannot evict pod as it would violate the pod's disruption budget.
        | error when evicting pods/"<pod>" -n "default" (will retry after 5s): Cannot evict pod as it would violate the pod's disruption budget.
        | ... 12 more lines
ok      article  with the default IfHealthyBudget behaviour the drain waits for the unready pod instead of evicting it
        $ kubectl delete pdb mcp-memory
        | poddisruptionbudget.policy "mcp-memory" deleted from default namespace
        remove the default-policy budget
        $ kubectl apply -f pdb.yaml
        | poddisruptionbudget.policy/mcp-memory created
        apply the article's PodDisruptionBudget with unhealthyPodEvictionPolicy AlwaysAllow
        $ kubectl drain worker-1 --ignore-daemonsets --delete-emptydir-data --timeout=90s
        | node/worker-1 already cordoned
        | evicting pod default/<pod>
        | pod/<pod> evicted
        | node/worker-1 drained
ok      article  with maxUnavailable 1 and unhealthyPodEvictionPolicy AlwaysAllow the drain completes even with the unready pod
        $ kubectl apply -f workers.yaml
        | service/mcp-memory-workers-headless created
        | statefulset.apps/mcp-memory-workers created
        deploy the StatefulSet workers with their headless Service
        $ kubectl get pvc data-mcp-memory-workers-2 -o 'jsonpath={.metadata.name}'
        | data-mcp-memory-workers-2
        each worker gets its own volume claim
        $ kubectl scale statefulset mcp-memory-workers --replicas=1
        | statefulset.apps/mcp-memory-workers scaled
        scale the workers down to one replica
        $ kubectl get pods -l app=mcp-memory-workers -o 'jsonpath={.items[*].metadata.name}'
        | mcp-memory-workers-0
ok      open     only the first worker pod remains
        $ kubectl get pvc -o custom-columns=NAME:.metadata.name
        | NAME
        | data-mcp-memory-workers-0
        | data-mcp-memory-workers-1
        | data-mcp-memory-workers-2
ok      article  scaling the StatefulSet down does not delete its volumes by default

Not tested: anything inside a container, and what the kubelet, the network and storage do. The nodes and pods only pl
…
```

The test covers what its output lists. Addresses and names of machines are left out of the output.

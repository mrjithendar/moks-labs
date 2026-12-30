# Verify a Deployment rollout after kubectl apply: rollout status gate, progress deadline and undo, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- kubectl apply of a broken pod template exits 0 and prints configured even though the new pods never become ready
- re-applying an unchanged manifest reports unchanged
- kubectl rollout status returns zero when a rollout completes
- kubectl rollout status returns non-zero when the Deployment exceeds its progress deadline
- the controller sets the Progressing condition to False with reason ProgressDeadlineExceeded
- the progressDeadlineSeconds can be read back from the Deployment with jsonpath
- during a failed rolling update the old pods stay available
- kubectl rollout undo restores the previous pod template and the rollout then completes

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 3 minutes.

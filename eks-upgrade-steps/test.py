"""The commands of an EKS upgrade and its rollback, against AWS's own emulator.

"article": the article states it. "open": the article leaves it open, and this run answers it for the emulator.
"""
import json

from emulator import Emulator, check, finish, show, until

OLD, NEW, NEXT = "1.34", "1.35", "1.36"
CLUSTER, NODES = "my-cluster", "app-nodes"


def main(aws):
    _, subnets = aws.network()
    cluster_role = aws.role("cluster", "eks.amazonaws.com", "AmazonEKSClusterPolicy")
    node_role = aws.role("nodes", "ec2.amazonaws.com", "AmazonEKSWorkerNodePolicy", "AmazonEKS_CNI_Policy", "AmazonEC2ContainerRegistryReadOnly")

    def cluster(name=CLUSTER):
        c = aws("eks", "describe-cluster", "--name", name)["cluster"]
        return c["version"], c["status"]

    def create(name, version):
        aws("eks", "create-cluster", "--name", name, "--kubernetes-version", version, "--role-arn", cluster_role,
            "--resources-vpc-config", f"subnetIds={','.join(subnets)}")
        return until(lambda: cluster(name), (version, "ACTIVE"))

    def nodes():
        n = aws("eks", "describe-nodegroup", "--cluster-name", CLUSTER, "--nodegroup-name", NODES)["nodegroup"]
        return n["version"], n["status"]

    def addon():
        a = aws("eks", "describe-addon", "--cluster-name", CLUSTER, "--addon-name", "vpc-cni", "--query", "addon.[addonVersion,status]")
        return a

    def move(version, *more, name=CLUSTER):
        """update-cluster-version, then describe-update until it ends: the update's type and status, or the refusal."""
        out, error = aws.run("eks", "update-cluster-version", "--name", name, "--kubernetes-version", version, *more)
        if error:
            return error
        number, kind = out["update"]["id"], out["update"]["type"]
        return f"{kind} " + until(lambda: aws("eks", "describe-update", "--name", name, "--update-id", number)["update"]["status"], "Successful")

    def insights(category):
        return aws("eks", "list-insights", "--cluster-name", CLUSTER, "--filter", json.dumps({"categories": [category]}))["insights"]

    versions = aws("eks", "describe-cluster-versions")["clusterVersions"]
    check("article", "describe-cluster-versions gives a status and an end of support for each version",
          versions and all(v.get("versionStatus") and v.get("endOfStandardSupportDate") for v in versions), versions[:1])
    check("article", "the statuses include STANDARD_SUPPORT", "STANDARD_SUPPORT" in {v["versionStatus"] for v in versions}, versions)

    seen = create(CLUSTER, OLD)
    check("setup", f"a cluster at {OLD}", seen == (OLD, "ACTIVE"), seen)
    aws("eks", "create-nodegroup", "--cluster-name", CLUSTER, "--nodegroup-name", NODES, "--node-role", node_role, "--subnets", *subnets)
    seen = until(nodes, (OLD, "ACTIVE"), 180)
    check("setup", f"with a managed node group at {OLD}", seen == (OLD, "ACTIVE"), seen)
    aws("eks", "create-addon", "--cluster-name", CLUSTER, "--addon-name", "vpc-cni")
    seen = until(lambda: addon()[1], "ACTIVE")
    check("setup", "and the VPC CNI add-on", seen == "ACTIVE", seen)
    before = addon()

    print("\nThe control plane")
    seen = move(NEXT)
    check("article", f"from {OLD} to {NEXT}, two minor versions, is refused", "InvalidParameterException" in seen and cluster()[0] == OLD, seen)
    show("the refusal:", seen)
    seen = move(NEW)
    check("article", f"from {OLD} to {NEW} works: describe-update ends at Successful", seen == "VersionUpdate Successful" and cluster()[0] == NEW, seen)
    check("article", "the managed node group is not upgraded with it", nodes()[0] == OLD, nodes())
    check("article", "nor is the add-on", addon() == before, addon())

    print("\nThe managed node group, one version behind")
    seen = move(NEXT)
    check("open", f"the next step to {NEXT} is refused while it is behind", "InvalidStateException" in seen and cluster()[0] == NEW, seen)
    show("the refusal:", seen)
    ready = insights("UPGRADE_READINESS")
    check("open", "list-insights takes the category UPGRADE_READINESS, and one insight has an error",
          "ERROR" in {i["insightStatus"]["status"] for i in ready}, ready)
    show("the insights:", *(f"{i['insightStatus']['status']:<8} {i['name']}" for i in ready))
    aws("eks", "update-nodegroup-version", "--cluster-name", CLUSTER, "--nodegroup-name", NODES, "--kubernetes-version", NEW)
    seen = until(nodes, (NEW, "ACTIVE"), 180)
    check("open", f"update-nodegroup-version takes --kubernetes-version, and the node group moves to {NEW}", seen == (NEW, "ACTIVE"), seen)
    seen = move(NEXT)
    check("open", f"then {NEW} to {NEXT} works", seen == "VersionUpdate Successful", seen)

    print("\nRollback")
    ready = insights("ROLLBACK_READINESS")
    check("article", "list-insights takes the category ROLLBACK_READINESS", bool(ready), ready)
    seen = aws("eks", "describe-insight", "--cluster-name", CLUSTER, "--id", ready[0]["id"])["insight"]
    check("article", "describe-insight gives the details of one", seen["category"] == "ROLLBACK_READINESS", seen)
    create("no-nodes", OLD)
    move(NEW, name="no-nodes")
    seen = move(OLD, name="no-nodes")
    check("article", f"the same command with the previous version rolls {NEW} back to {OLD}",
          seen == "VersionRollback Successful" and cluster("no-nodes")[0] == OLD, seen)
    create("born-new", NEW)
    show(f"a cluster created at {NEW}, asked for {OLD}:", move(OLD, name="born-new"))
    show("AWS checks the version that a cluster was created at. If the line above is a rollback, the emulator doesn't.")
    print("\nNot shown here: downtime, draining, real nodes, the 7-day window, or how long an update takes.")


if __name__ == "__main__":
    with Emulator() as emulator:
        main(emulator)
    finish()

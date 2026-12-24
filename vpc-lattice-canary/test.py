"""A canary on VPC Lattice listener rules, against AWS's own emulator: header rule, weights, rollback, and what is refused.

"article": the article states it. "open": the article leaves it open, and this run answers it for the emulator.
"""
import json
import urllib.error
import urllib.request
import zipfile
from collections import Counter

from emulator import Emulator, check, finish, show, until

ANSWER = 'def handler(event, context):\n    return {"statusCode": 200, "headers": {"content-type": "text/plain"}, "body": "%s"}\n'


def main(aws):
    vpc, _ = aws.network()
    role = aws.role("function", "lambda.amazonaws.com", "service-role/AWSLambdaBasicExecutionRole")
    groups = {}
    for name in ("checkout-stable", "checkout-canary"):
        # Each version is a function that answers with its own name, so an answer says where the request went.
        package = aws.home / f"{name}.zip"
        with zipfile.ZipFile(package, "w") as z:
            z.writestr("app.py", ANSWER % name)
        arn = aws("lambda", "create-function", "--function-name", name, "--runtime", "python3.13", "--handler", "app.handler",
                  "--role", role, "--zip-file", f"fileb://{package}")["FunctionArn"]
        until(lambda n=name: aws("lambda", "get-function", "--function-name", n)["Configuration"]["State"], "Active")
        groups[name] = aws("vpc-lattice", "create-target-group", "--name", name, "--type", "LAMBDA")["id"]
        aws("vpc-lattice", "register-targets", "--target-group-identifier", groups[name], "--targets", f"id={arn}")
    network = aws("vpc-lattice", "create-service-network", "--name", "shop")["id"]
    service = aws("vpc-lattice", "create-service", "--name", "checkout")["id"]
    aws("vpc-lattice", "create-service-network-vpc-association", "--service-network-identifier", network, "--vpc-identifier", vpc)
    aws("vpc-lattice", "create-service-network-service-association", "--service-network-identifier", network, "--service-identifier", service)

    def forward(stable=0, canary=0):
        weights = {"checkout-stable": stable, "checkout-canary": canary}
        return json.dumps({"forward": {"targetGroups": [{"targetGroupIdentifier": groups[n], "weight": w} for n, w in weights.items()]}})

    listener = aws("vpc-lattice", "create-listener", "--service-identifier", service, "--name", "http", "--protocol", "HTTP", "--port", "80",
                   "--default-action", forward(stable=100))["id"]
    where = ("--service-identifier", service, "--listener-identifier", listener)

    def rule(name, priority, action, match):
        return aws("vpc-lattice", "create-rule", *where, "--name", name, "--priority", str(priority), "--action", action,
                   "--match", json.dumps({"httpMatch": match}))["id"]

    def update(number, action):
        return aws.run("vpc-lattice", "update-rule", *where, "--rule-identifier", number, "--action", action)[1]

    def ask(times=1, path="/", method="GET", **headers):
        """Sends requests to the service: how often each version, or each status, answered."""
        seen = Counter()
        for _ in range(times):
            # The emulator picks the listener by the port in Host. Without a port it takes the service's first listener.
            request = urllib.request.Request(f"{aws.url}/_aws/vpc-lattice/{service}{path}", method=method,
                                             headers={"Host": "127.0.0.1", **{k.replace("_", "-"): v for k, v in headers.items()}})
            try:
                with urllib.request.urlopen(request, context=aws.tls, timeout=60) as answer:
                    seen[answer.read().decode()[:60]] += 1
            except urllib.error.HTTPError as error:
                seen[f"HTTP {error.code}"] += 1
        return dict(seen)

    stable, canary = {"checkout-stable": 5}, {"checkout-canary": 5}
    seen = until(lambda: ask(5), stable, 60)
    check("setup", "with the default rule alone, stable answers", seen == stable, seen)

    print("\nTesters by header")
    rule("testers", 10, forward(canary=100), {"headerMatches": [{"name": "x-canary", "match": {"exact": "true"}}]})
    split = rule("split", 20, forward(stable=90, canary=10), {"pathMatch": {"match": {"prefix": "/"}}})
    seen = ask(5, x_canary="true")
    check("article", "x-canary: true goes to the canary, ahead of the split", seen == canary, seen)
    seen = ask(5, X_CANARY="TRUE")
    check("article", "the header's name and value match in any case", seen == canary, seen)
    seen = ask(5, x_canary="false")
    check("article", "x-canary: false does not", seen == stable, seen)

    print("\nWeights and rollback")
    show("100 requests at 90/10:", ask(100))
    show("the emulator sends every request to the heavier group, so this run says nothing about how AWS splits 90/10")
    error = update(split, forward(stable=0, canary=100))
    seen = ask(5)
    check("article", "update-rule changes the weights of a rule that is not the default", not error and seen == canary, error or seen)
    seen = {path: ask(1, path=path) for path in ("/", "/cart", "/cart/items?id=1", "/Cart/")}
    seen["POST /cart"] = ask(1, path="/cart", method="POST")
    check("open", "the path prefix / covers every request tried", all(s == {"checkout-canary": 1} for s in seen.values()), seen)
    show("tried:", *seen)
    error = update(split, forward(stable=100, canary=0))
    seen = ask(20)
    check("article", "weight 0 for the canary sends everyone else to stable", not error and seen == {"checkout-stable": 20}, error or seen)
    seen = ask(5, x_canary="true")
    check("article", "testers stay on the canary until the header rule changes too", seen == canary, seen)
    error = update(split, forward(stable=1000, canary=0))
    check("article", "a weight above 999 is refused", bool(error), error)
    show("the refusal:", error)

    print("\nThe default rule and fixed responses")
    default = next(r["id"] for r in aws("vpc-lattice", "list-rules", *where)["items"] if r["isDefault"])
    error = update(default, forward(canary=100))
    check("article", "update-rule can't change the default rule", bool(error), error)
    show("the refusal:", error)
    _, error = aws.run("vpc-lattice", "delete-rule", *where, "--rule-identifier", default)
    check("article", "it can't be deleted", bool(error), error)
    _, error = aws.run("vpc-lattice", "update-listener", *where, "--default-action", forward(canary=100))
    if error and "NotImplemented" in error:
        show("not checked: this version of the emulator has no update-listener, the command for the default rule's action", error)
    else:
        check("article", "update-listener changes its action", not error, error)
    taken = {status: update(split, json.dumps({"fixedResponse": {"statusCode": status}})) is None for status in (200, 403, 404, 500, 503)}
    check("article", "a fixed response takes 404 and 500 only", [s for s, ok in taken.items() if ok] == [404, 500], taken)
    print("\nNot shown here: a real split, how fast a change reaches clients, the Gateway API controller, Istio or Kong.")


if __name__ == "__main__":
    with Emulator() as emulator:
        main(emulator)
    finish()

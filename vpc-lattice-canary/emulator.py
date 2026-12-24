"""AWS's emulator (aws-emulator) for one test, and the AWS CLI pointed at it. The same file is in every test that uses it,
because a test sees only its own folder. No AWS account and no real credentials: every request goes to this machine."""
import json
import os
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

failed = 0


def check(kind, words, ok, seen=""):
    global failed
    failed += not ok
    print(f"{'ok    ' if ok else 'NOT OK'}  {kind:<8} {words}" + ("" if ok else f"\n        seen: {str(seen)[-800:]!r}"), flush=True)


def show(title, *lines):
    print(f"        {title}")
    print("".join(f"        | {line}\n" for line in lines), end="", flush=True)


def until(read, wanted, seconds=120):
    """What read() gives once it is what is wanted, or after that many seconds."""
    end = time.monotonic() + seconds
    while (value := read()) != wanted and time.monotonic() < end:
        time.sleep(0.5)
    return value


class Emulator:
    def __enter__(self):
        self.home = Path(tempfile.mkdtemp())
        self.log = self.home / "emulator.log"
        env = {k: v for k, v in os.environ.items() if not k.startswith("AWS_")}
        env |= {"HOME": str(self.home), "EMULATOR_TELEMETRY": "off"}
        with self.log.open("w") as log:
            self.process = subprocess.Popen(["aws-emulator", "-p", "0"], env=env, stdout=log, stderr=subprocess.STDOUT)
        if not until(self.address, True, 60):
            sys.exit(f"The emulator does not start: {self.log.read_text()[-1500:]}")
        files = self.home / ".aws/emulator" / self.url.rsplit(":", 1)[1]
        self.tls = ssl.create_default_context(cafile=str(files / "ca.pem"))
        self.env = {**env, "AWS_ENDPOINT_URL": self.url, "AWS_CA_BUNDLE": str(files / "ca.pem"), "AWS_CONFIG_FILE": str(files / "config"),
                    "AWS_SHARED_CREDENTIALS_FILE": str(files / "emulator_credentials"), "AWS_EC2_METADATA_DISABLED": "true",
                    "AWS_DISABLE_HOST_PREFIX_INJECTION": "true", "AWS_REGION": "us-east-1", "AWS_DEFAULT_REGION": "us-east-1", "AWS_PAGER": ""}
        if until(self.healthy, True, 60) is not True or self("sts", "get-caller-identity")["Account"] != "0" * 12:
            sys.exit(f"The emulator does not answer: {self.log.read_text()[-1500:]}")
        version = subprocess.run(["aws-emulator", "-v"], env=env, capture_output=True, text=True).stdout.split("\n")[0]
        print(f"AWS's emulator, {version.lower()}, on this machine. No AWS account: this shows what the commands do, not what AWS does.\n")
        return self

    def address(self):
        """True once the log names the address that the emulator took; the port is a free one."""
        for line in self.log.read_text().splitlines():
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            found = entry.get("endpoint_url") or entry.get("fields", {}).get("endpoint_url")
            if found:
                self.url = found
                return True
        if self.process.poll() is not None:
            sys.exit(f"The emulator stopped: {self.log.read_text()[-1500:]}")
        return False

    def healthy(self):
        try:
            return urllib.request.urlopen(f"{self.url}/__admin/health", context=self.tls, timeout=5).read() == b"ok"
        except OSError:
            return False

    def run(self, *args):
        """One AWS CLI command: its answer and None, or None and the error in AWS's words."""
        r = subprocess.run(["aws", *args, "--output", "json"], env=self.env, capture_output=True, text=True, timeout=120)
        if r.returncode:
            return None, " ".join(r.stderr.split()).replace("aws: [ERROR]: ", "").split(" Additional error details")[0]
        return json.loads(r.stdout) if r.stdout.strip() else {}, None

    def __call__(self, *args):
        """One AWS CLI command that must work."""
        out, error = self.run(*args)
        if error:
            sys.exit(f"aws {' '.join(args)[:200]}\n{error}")
        return out

    def network(self):
        vpc = self("ec2", "create-vpc", "--cidr-block", "10.0.0.0/16")["Vpc"]["VpcId"]
        return vpc, [self("ec2", "create-subnet", "--vpc-id", vpc, "--cidr-block", f"10.0.{n}.0/24", "--availability-zone", f"us-east-1{zone}")["Subnet"]["SubnetId"]
                     for n, zone in ((1, "a"), (2, "b"))]

    def role(self, name, service, *policies):
        trust = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Principal": {"Service": service}, "Action": "sts:AssumeRole"}]}
        arn = self("iam", "create-role", "--role-name", name, "--assume-role-policy-document", json.dumps(trust))["Role"]["Arn"]
        for policy in policies:
            self("iam", "attach-role-policy", "--role-name", name, "--policy-arn", f"arn:aws:iam::aws:policy/{policy}")
        return arn

    def __exit__(self, *_):
        self.process.terminate()
        self.process.wait(30)


def finish():
    print(f"\n{'Every check is as expected.' if not failed else f'{failed} not as expected.'}")
    sys.exit(1 if failed else 0)

"""Check only nonsecret runtime isolation evidence from docker inspect."""
import json
from pathlib import Path
import sys


def verify_runtime(containers: list[dict]) -> dict:
    assert len(containers) == 1, "Expected exactly one API container"
    container = containers[0]
    host = container["HostConfig"]
    assert container["State"]["Health"]["Status"] == "healthy"
    assert host["NetworkMode"] == "none"
    assert host["RestartPolicy"]["Name"] == "no"
    assert host["ReadonlyRootfs"] is True
    assert not host["PortBindings"]
    assert not container["Mounts"]
    assert "AUTO_SUBMIT_ENABLED=false" in container["Config"]["Env"]
    return {"health": "healthy", "network": "none", "restart": "no",
            "mounts": 0, "published_ports": 0, "auto_submit_enabled": False}


if __name__ == "__main__":
    print(json.dumps(verify_runtime(json.loads(Path(sys.argv[1]).read_text()))))

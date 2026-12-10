
import subprocess


def reset_netem(interface):
    """Usuwa kolejkę netem, jeśli istnieje."""

    current = subprocess.run(
        ["tc", "qdisc", "show", "dev", interface],
        capture_output=True,
        text=True,
        check=True
    )

    # Nie próbujemy usuwać domyślnej kolejki noqueue.
    if "qdisc netem" not in current.stdout:
        return

    result = subprocess.run(
        ["sudo", "-n", "tc", "qdisc", "del",
         "dev", interface, "root"],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Nie udało się zresetować netem: {result.stderr.strip()}"
        )


def apply_netem(interface, delay_ms, loss_percent):
    """Ustawia opóźnienie i straty pakietów."""

    reset_netem(interface)

    if delay_ms == 0 and loss_percent == 0:
        print(f"NETEM: {interface} | baseline (bez zakłóceń)")
        return

    command = [
        "sudo", "-n", "tc", "qdisc", "replace",
        "dev", interface, "root", "netem"
    ]

    if delay_ms > 0:
        command += ["delay", f"{delay_ms}ms"]

    if loss_percent > 0:
        command += ["loss", f"{loss_percent}%"]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Nie udało się ustawić netem: {result.stderr.strip()}"
        )

    print(
        f"NETEM: {interface} | opóźnienie={delay_ms}ms "
        f"| straty={loss_percent}%"
    )

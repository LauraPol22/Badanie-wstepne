
import subprocess
from netem import apply_netem, reset_netem

INTERFACE = "lo"

SCENARIOS = [
    ("baseline", 0, 0),
    ("latency", 50, 0),
    ("latency_loss", 50, 1),
]


def show_qdisc():
    subprocess.run(
        ["tc", "qdisc", "show", "dev", INTERFACE],
        check=True
    )


try:
    for name, delay, loss in SCENARIOS:
        print(f"\n===== TEST: {name} =====")

        apply_netem(INTERFACE, delay, loss)

        print("AKTUALNA KONFIGURACJA:")
        show_qdisc()

        input("Naciśnij Enter, aby przejść do resetu...")

        reset_netem(INTERFACE)

        print("PO RESECIE:")
        show_qdisc()

finally:
    print("\nKOŃCOWY RESET")
    reset_netem(INTERFACE)
    show_qdisc()

print("\nTEST ZAKOŃCZONY")

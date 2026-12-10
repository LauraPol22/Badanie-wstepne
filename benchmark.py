
import csv
import subprocess
import yaml
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

from netem import apply_netem, reset_netem


CONFIG_FILE = "config.yaml"


def load_config():
    with open(CONFIG_FILE, "r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    required = [
        "server_url",
        "netem_interface",
        "files",
        "protocols",
        "concurrency_levels",
        "repeats",
        "network_scenarios",
        "output"
    ]

    for key in required:
        if key not in config:
            raise ValueError(f"Brak pola '{key}' w {CONFIG_FILE}")

    return config


def empty_result(error=""):
    return {
        "http_version": "",
        "http_code": "",
        "time_connect": "",
        "time_appconnect": "",
        "time_starttransfer": "",
        "time_total": "",
        "size_bytes": "",
        "expected_size_bytes": "",
        "speed_download": "",
        "error": error
    }


def measure(url, options, expected_size):
    write_format = (
        "%{http_version}|%{http_code}|"
        "%{time_connect}|%{time_appconnect}|"
        "%{time_starttransfer}|%{time_total}|"
        "%{size_download}|%{speed_download}"
    )

    command = [
        "curl", "-k", "-sS",
        *options,
        "-o", "/dev/null",
        "-w", write_format,
        url
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=60
        )

        values = result.stdout.strip().split("|")

        if len(values) != 8:
            return empty_result(
                f"Niepoprawne dane pomiarowe; curl: {result.stderr.strip()}"
            )

        version, code, connect, appconnect, ttfb, total, size, speed = values

        actual_size = int(float(size))
        http_code = int(code)

        errors = []

        if result.returncode != 0:
            errors.append(
                f"CURL_ERROR ({result.returncode}): {result.stderr.strip()}"
            )

        if http_code != 200:
            errors.append(f"HTTP_CODE_{http_code}")

        if actual_size != expected_size:
            errors.append(
                f"SIZE_MISMATCH: expected={expected_size}, actual={actual_size}"
            )

        return {
            "http_version": version,
            "http_code": http_code,
            "time_connect": float(connect),
            "time_appconnect": float(appconnect),
            "time_starttransfer": float(ttfb),
            "time_total": float(total),
            "size_bytes": actual_size,
            "expected_size_bytes": expected_size,
            "speed_download": float(speed),
            "error": "; ".join(errors)
        }

    except subprocess.TimeoutExpired:
        return empty_result("TIMEOUT")

    except Exception as error:
        return empty_result(str(error))


def run_batch(url, options, expected_size, concurrency):
    results = []

    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [
            executor.submit(measure, url, options, expected_size)
            for _ in range(concurrency)
        ]

        for future in as_completed(futures):
            results.append(future.result())

    return results


def warm_up(config, files, protocols):
    print("\nWARM-UP: przygotowanie serwera")

    for filename, expected_size in files.items():
        for protocol, options in protocols.items():
            url = config["server_url"] + filename

            result = measure(url, options, expected_size)

            if result["error"]:
                print(
                    f"Warm-up ERROR: {protocol}, {filename}: "
                    f"{result['error']}"
                )
            else:
                print(
                    f"Warm-up OK: {protocol}, {filename}, "
                    f"HTTP {result['http_code']}, "
                    f"rozmiar {result['size_bytes']} B"
                )


def main():
    config = load_config()

    interface = config["netem_interface"]
    output = config["output"]

    files = {
        item["name"]: item["expected_size"]
        for item in config["files"]
    }

    protocols = {
    name: (
        settings["curl_option"]
        if isinstance(settings["curl_option"], list)
        else [settings["curl_option"]]
    )
    for name, settings in config["protocols"].items()
    }

    concurrency_levels = config["concurrency_levels"]
    repeats = config["repeats"]
    scenarios = config["network_scenarios"]

    fields = [
        "timestamp",
        "scenario",
        "delay_ms",
        "loss_percent",
        "protocol",
        "file",
        "concurrency",
        "repeat",
        "request_number",
        "http_version",
        "http_code",
        "time_connect",
        "time_appconnect",
        "time_starttransfer",
        "time_total",
        "size_bytes",
        "expected_size_bytes",
        "speed_download",
        "error"
    ]

    print("KONFIGURACJA")
    print(f"Interfejs: {interface}")
    print(f"Scenariusze: {len(scenarios)}")
    print(f"Pliki: {len(files)}")
    print(f"Powtórzenia: {repeats}")
    print(f"Wyniki: {output}")

    try:
        # Przygotowanie serwera bez dodatkowych zakłóceń.
        reset_netem(interface)
        warm_up(config, files, protocols)

        with open(output, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fields)
            writer.writeheader()
            csvfile.flush()

            for scenario in scenarios:
                scenario_name = scenario["name"]
                delay_ms = scenario["delay_ms"]
                loss_percent = scenario["loss_percent"]

                print("\n" + "=" * 65)
                print(f"SCENARIUSZ: {scenario_name}")
                print(
                    f"Opóźnienie: {delay_ms} ms | "
                    f"Straty: {loss_percent}%"
                )
                print("=" * 65)

                try:
                    apply_netem(
                        interface,
                        delay_ms,
                        loss_percent
                    )

                    for filename, expected_size in files.items():
                        url = config["server_url"] + filename

                        for concurrency in concurrency_levels:
                            for repeat in range(1, repeats + 1):
                                for protocol, options in protocols.items():

                                    results = run_batch(
                                        url,
                                        options,
                                        expected_size,
                                        concurrency
                                    )

                                    for request_number, result in enumerate(
                                        results, 1
                                    ):
                                        row = {
                                            "timestamp": datetime.now().isoformat(
                                                timespec="seconds"
                                            ),
                                            "scenario": scenario_name,
                                            "delay_ms": delay_ms,
                                            "loss_percent": loss_percent,
                                            "protocol": protocol,
                                            "file": filename,
                                            "concurrency": concurrency,
                                            "repeat": repeat,
                                            "request_number": request_number,
                                            **result
                                        }

                                        writer.writerow(row)
                                        csvfile.flush()

                                        if result["error"]:
                                            print(
                                                f"ERROR | {scenario_name} | "
                                                f"{protocol} | {filename} | "
                                                f"C={concurrency} | "
                                                f"próba={repeat} | "
                                                f"{result['error']}"
                                            )
                                        else:
                                            print(
                                                f"{scenario_name:14} | "
                                                f"{protocol:6} | "
                                                f"{filename:8} | "
                                                f"C={concurrency} | "
                                                f"próba={repeat} | "
                                                f"żądanie={request_number} | "
                                                f"TTFB={result['time_starttransfer']:.4f}s | "
                                                f"Total={result['time_total']:.4f}s"
                                            )

                finally:
                    print(f"\nRESET: przywracanie interfejsu {interface}")
                    reset_netem(interface)

    finally:
        # Zabezpieczenie również przy wyjątku lub Ctrl+C.
        print("\nKOŃCOWY RESET NETEM")
        reset_netem(interface)

    print(f"\nZakończono. Wyniki zapisano w: {output}")


if __name__ == "__main__":
    main()

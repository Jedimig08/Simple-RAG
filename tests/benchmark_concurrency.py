import time
from concurrent.futures import ThreadPoolExecutor

import ollama


MODEL = "hf.co/CompendiumLabs/bge-base-en-v1.5-gguf"
BATCH = ["benchmark text " * 100] * 32


def embed(_):
    return ollama.embed(model=MODEL, input=BATCH)


def measure(workers):
    times = []

    for _ in range(3):
        start = time.perf_counter()

        with ThreadPoolExecutor(max_workers=workers) as pool:
            list(pool.map(embed, range(4)))

        times.append(time.perf_counter() - start)

    return min(times)


def main():
    embed(0)

    one_worker = measure(1)
    four_workers = measure(4)

    print(f"1 worker:   {one_worker:.2f} seconds")
    print(f"4 workers:  {four_workers:.2f} seconds")
    print(f"Speedup:    {one_worker / four_workers:.2f}x")


if __name__ == "__main__":
    main()

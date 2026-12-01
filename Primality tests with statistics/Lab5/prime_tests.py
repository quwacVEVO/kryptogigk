import random
import time
import math
import csv

def pow_mod2(a, k, n):
    '''Returns w = a^k mod n.'''

    k_bin = bin(k)[2:] # The function bin() adds a prefix '0b'
    w = 1

    for i in range(len(k_bin)):
        w = (w*w) % n

        if k_bin[i] == "1":
            w = (w*a) % n

    return w

def Naive(a: int):
    start_time = time.perf_counter()

    # We handle a < 2 separately so that range(2, math.isqrt(a) + 1) is valid
    if a < 2: return (False, time.perf_counter() - start_time)

    for i in range(2, math.isqrt(a) + 1):
        if a % i == 0:
            return (False, time.perf_counter() - start_time)
    return (True, time.perf_counter() - start_time)

def Fermat(a: int, s: int):
    start_time = time.perf_counter()

    # We handle a < 4 separately so that (2, a-2) is valid
    if a < 2:
        return (False, time.perf_counter() - start_time)
    if a == 2 or a == 3:
        return (True, time.perf_counter() - start_time)

    for _ in range(s):
        t = random.randint(2, a - 2)
        if pow_mod2(t, a - 1, a) != 1:
            return (False, time.perf_counter() - start_time)
    return (True, time.perf_counter() - start_time)

def FindUR(a: int):
    '''Returns a pair (u, r) such that a - 1 = 2^u * r where r is odd.'''
    u = 0
    r = a - 1

    while r % 2 == 0:
        u += 1
        r //= 2

    return (u, r)

def MillerRabin(a: int, s: int):
    start_time = time.perf_counter()

    # We handle a < 4 separately so that randint(2, a - 2) is valid
    if a < 2:
        return (False, time.perf_counter() - start_time)
    if a == 2 or a == 3:
        return (True, time.perf_counter() - start_time)
    # MR requires odd a; for even a we have u = 0 and the while loop below may never terminate
    if a % 2 == 0:
        return (False, time.perf_counter() - start_time)

    (u, r) = FindUR(a)

    for _ in range(s):
        t = random.randint(2, a - 2)
        z = pow_mod2(t, r, a)
        if z != 1:
            j = 0
            while z != a - 1:
                z = pow_mod2(z, 2, a)
                j += 1
                if z == 1 or j == u:
                    return (False, time.perf_counter() - start_time)
    return (True, time.perf_counter() - start_time)

def RunTests(a: int):
    total_start = time.perf_counter()

    test1, time1 = Naive(a)
    test2, time2 = Fermat(a, 5) # We choose s = 5
    test3, time3 = MillerRabin(a, 5) # We choose s = 5

    result = test1 and test2 and test3

    total_time = time.perf_counter() - total_start

    return {
        "Number": a,
        "Naive": test1,
        "Naive_time": time1,
        "Fermat": test2,
        "Fermat_time": time2,
        "MillerRabin": test3,
        "MillerRabin_time": time3,
        "End_result": result,
        "Total_time": total_time
    }

def SaveResults(numbers: list[int], filename="results.csv"):
    with open(filename, "w", newline="", encoding="utf-8") as file:

        writer = csv.writer(file, delimiter=";")

        writer.writerow([
            "Number",
            "Naive",
            "Naive Time",
            "Fermat",
            "Fermat Time",
            "Miller-Rabin",
            "Miller-Rabin Time",
            "End result",
            "Total time"
        ])

        for number in numbers:
            result = RunTests(number)

            writer.writerow([
                result["Number"],
                result["Naive"],
                result["Naive_time"],
                result["Fermat"],
                result["Fermat_time"],
                result["MillerRabin"],
                result["MillerRabin_time"],
                result["End_result"],
                result["Total_time"]
            ])

    print(f"The results have been saved to the file {filename}")

def LoadNumbers(filename: str) -> list[int]:
    with open(filename, "r", encoding="utf-8") as file:
        return [int(line.strip()) for line in file if line.strip()]

if __name__ == "__main__":
    input_filename = "ciag_z_kolizjami.txt"
    output_filename = "results_gr2_z_kolizjami.csv"

    numbers = LoadNumbers(input_filename)
    SaveResults(numbers, output_filename)
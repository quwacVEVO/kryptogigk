import math
from sympy import primefactors
from collections import Counter

def lcg(a, c, m, seed):
    return (a * seed + c) % m

def generate_random(K, min_val, max_val, seed, a=1103515245, c=12345, m=2147483648):
    if K > (max_val - min_val + 1):
        exit("K > zakres liczb (brak możliwości wygenerowania bez kolizji)")

    num_list = []
    seen = set()
    curr = seed

    while len(num_list) < K:
        curr = lcg(a, c, m, curr)
        val = min_val + (curr % (max_val - min_val + 1))
        if val not in seen:
            seen.add(val)
            num_list.append(val)

    with open("random_list.txt", "w", encoding="utf-8") as f:
        for s in num_list:
            f.write(f"{s}\n")
    print('output saved to "random_list.txt".')

def generate_custom(check = True):
    # check - opcja dodatkowa, jakby ktoś potrzebowal DOWOLNEGO zestawu do LCG, check = False nie daje gwarancji ze LCG wypluje cos sensownego
    user_seed, m, b, a, k = 0, 0, 0, 0, 0
    if check:
        for var in ["seed", "m", "b", "a", "k"]:
            user_input = int(input(f"input {var}\n-> "))
            match var:
                case "seed":
                    user_seed = user_input
                case "m":
                    if user_input < 1:
                        exit("m >= 1 required")
                    m = user_input
                case "b":
                    if math.gcd(m, user_input) != 1:
                        exit("gcd(m, b) == 1 required")
                    b = user_input
                case "a":
                    for d in primefactors(m):
                        if (user_input - 1) % d != 0:
                            exit("a-1 % d == 0 required for all prime divisors (d) of m")
                    if m % 4 == 0 and (user_input - 1) % 4 != 0:
                        exit("a-1 % 4 == 0 required when m is divisible by 4")
                    a = user_input
                case "k":
                    if user_input < 1:
                        exit("k >= 1 required")
                    k = user_input
    else:
        for var in ["seed", "m", "b", "a", "k"]:
            user_input = int(input(f"input {var}\n-> "))
            match var:
                case "seed":
                    user_seed = user_input
                case "m":
                    m = user_input
                case "b":
                    b = user_input
                case "a":
                    a = user_input
                case "k":
                    if user_input < 1:
                        exit("k >= 1 required")
                    k = user_input
    seeds = []
    seed = user_seed
    for _ in range(k):
        seed = lcg(a, b, m, seed)
        seeds.append(seed)
    counts = Counter(seeds)
    duplicates = [item for item, count in counts.items() if count > 1]
    if len(duplicates)==0:
        print('ciag bez kolizji')
    else:
        seen = set()
        no_collision_len = 0
        for s in seeds:
            if s in seen:
                break
            seen.add(s)
            no_collision_len += 1
        print(f'ciag z kolizją, długosc ciagu (bez kolizji): {no_collision_len}')
    with open("lcg_output.txt", "w", encoding="utf-8") as f:
        for s in seeds:
            f.write(f"{s}\n")
    print('output saved to "lcg_output.txt".')

choice = input("1 - K liczb (własne parametry)\n2 - K liczb bez kolizji\n-> ")

if choice == "1":
    generate_custom()
elif choice == "2":
    k = int(input("input K\n-> "))
    min_v = int(input("input min\n-> "))
    max_v = int(input("input max\n-> "))
    seed = int(input("input seed\n-> "))
    generate_random(k, min_v, max_v, seed)
else:
    exit("invalid option")
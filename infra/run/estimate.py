"""Monthly USD sensitivity, excluding credits. Inputs and sources in ../checkpoint/COST.md."""


def costs(high):
    h = 730
    web, s3, requests = (350000, 150000, 5) if high else (8000, 2000, 0.1)
    storage, writes, reads = (250, 2000, 20000) if high else (50, 150, 1000)
    return {
        "SQL": h * ((0.0413 + 3.75 * 0.007) if high else 0.035),
        "SSD + backup": (40 if high else 10) * 0.17 + (20 if high else 5) * 0.08,
        "Redis": h * 0.049,
        "Pool": h * 3600 * (0.000011244 + (2 if high else 1) * 0.000001235),
        "Web + S3": (2 * web + s3) * (0.000024 + 0.0000025) + requests * 0.40,
        "GCS storage": storage * 0.02,
        "GCS requests": writes * 0.005 + reads * 0.0004,
        "Atlas Flex": 30 if high else 8,
        "NAT": h * (0.005 + 2 * 0.0014) + (20 if high else 1) * 0.045,
        "Transfers": (900 if high else 10) * 0.12,
        "Images and secrets": 4 * 0.10 + 7 * 0.06 + (10 if high else 1) * 0.03,
    }


if __name__ == "__main__":
    for size in [False, True]:
        rows = costs(size)
        print({k: round(v, 2) for k, v in rows.items()}, round(sum(rows.values()), 2))

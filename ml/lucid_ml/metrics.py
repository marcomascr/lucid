import numpy as np


def summary(y: np.ndarray, pred: np.ndarray) -> dict:
    """pred columns: 10th, 50th, 90th percentile. All in dollars."""
    err = np.abs(pred[:, 1] - y)
    return {
        "posts": int(len(y)),
        "median_abs_error": float(np.median(err)),
        "median_abs_pct_error": float(np.median(err / y)),
        "inside_range": float(np.mean((y >= pred[:, 0]) & (y <= pred[:, 2]))),
        "below_range": float(np.mean(y < pred[:, 0])),
        "above_range": float(np.mean(y > pred[:, 2])),
        "median_range_width": float(np.median(pred[:, 2] - pred[:, 0])),
    }


def gain_interval(y, model, baseline, groups, rounds: int = 1000, seed: int = 0) -> list[float]:
    """95% bootstrap interval for baseline error minus model error, resampling whole groups."""
    rng = np.random.default_rng(seed)
    e_model, e_base = np.abs(model - y), np.abs(baseline - y)
    _, inverse = np.unique(groups, return_inverse=True)
    members = np.split(np.argsort(inverse, kind="stable"), np.cumsum(np.bincount(inverse))[:-1])
    gains = []
    for _ in range(rounds):
        idx = np.concatenate([members[i] for i in rng.integers(0, len(members), len(members))])
        gains.append(np.median(e_base[idx]) - np.median(e_model[idx]))
    return [float(v) for v in np.percentile(gains, [2.5, 97.5])]

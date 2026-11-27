from typing import Any


def suppress_1d_counts(
    counts: list[int],
    threshold: int = 5,
    mask_label: str = "<5",
) -> list[int | str]:
    """Apply primary small-cell suppression (0 < v < threshold) + secondary complementary masking."""
    result: list[int | str] = list(counts)
    primary_indices: list[int] = []
    for idx, val in enumerate(counts):
        if 0 < val < threshold:
            result[idx] = mask_label
            primary_indices.append(idx)

    if len(primary_indices) == 1:
        candidates = [
            (val, idx)
            for idx, val in enumerate(counts)
            if idx not in primary_indices and val >= threshold
        ]
        if candidates:
            _, sec_idx = min(candidates, key=lambda pair: (pair[0], pair[1]))
            result[sec_idx] = mask_label

    return result


def suppress_dict_counts(
    mapping: dict[str, int],
    threshold: int = 5,
    mask_label: str = "<5",
) -> dict[str, int | str]:
    """Apply 1D primary + secondary suppression across a dict preserving key order."""
    keys = list(mapping.keys())
    suppressed = suppress_1d_counts(
        [int(mapping[k]) for k in keys],
        threshold=threshold,
        mask_label=mask_label,
    )
    return dict(zip(keys, suppressed, strict=True))


def suppress_table_rows(
    rows: list[dict[str, Any]],
    count_columns: list[str],
    threshold: int = 5,
    mask_label: str = "<5",
) -> list[dict[str, Any]]:
    """Apply iterative 2D (column-wise and row-wise) primary + secondary small-cell suppression."""
    if not rows or not count_columns:
        return [dict(r) for r in rows]

    out = [dict(r) for r in rows]
    n_rows = len(out)
    n_cols = len(count_columns)
    orig: list[list[int]] = [
        [int(row.get(col) or 0) for col in count_columns] for row in out
    ]
    masked: list[list[bool]] = [
        [0 < orig[r][c] < threshold for c in range(n_cols)] for r in range(n_rows)
    ]

    changed = True
    while changed:
        changed = False

        # Column-wise secondary suppression
        for c in range(n_cols):
            masked_rows = [r for r in range(n_rows) if masked[r][c]]
            if len(masked_rows) == 1:
                candidates = [
                    (orig[r][c], r)
                    for r in range(n_rows)
                    if not masked[r][c] and orig[r][c] > 0
                ]
                if candidates:
                    _, sec_r = min(candidates, key=lambda pair: (pair[0], pair[1]))
                    masked[sec_r][c] = True
                    changed = True

        # Row-wise secondary suppression (when table has >= 2 count columns)
        if n_cols >= 2:
            for r in range(n_rows):
                masked_cols = [c for c in range(n_cols) if masked[r][c]]
                if len(masked_cols) == 1:
                    candidates = [
                        (orig[r][c], c)
                        for c in range(n_cols)
                        if not masked[r][c] and orig[r][c] > 0
                    ]
                    if candidates:
                        _, sec_c = min(candidates, key=lambda pair: (pair[0], pair[1]))
                        masked[r][sec_c] = True
                        changed = True

    for r in range(n_rows):
        for c, col in enumerate(count_columns):
            out[r][col] = mask_label if masked[r][c] else orig[r][c]

    return out


def apply_geo_suppression(
    rows: list[dict[str, Any]],
    count_columns: list[str] | None = None,
    *,
    threshold: int = 5,
    mask_label: str = "<5",
) -> list[dict[str, Any]]:
    """FastAPI rollup helper applying 2D geographic small-cell suppression."""
    if not rows:
        return []
    cols = count_columns or [
        k
        for k, v in rows[0].items()
        if isinstance(v, int) and not isinstance(v, bool)
    ]
    return suppress_table_rows(
        rows,
        cols,
        threshold=threshold,
        mask_label=mask_label,
    )

def apply_policy(row, policy):
    row = row.copy()
    for pollutant, reduction in policy.items():
        row[pollutant] = row[pollutant] * (1 - reduction)
    return row

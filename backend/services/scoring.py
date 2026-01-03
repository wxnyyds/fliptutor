def heuristic_score(coverage_missing: int, errors: int, clarity_level: int) -> int:
    score = 100
    score -= min(coverage_missing * 8, 40)
    score -= min(errors * 12, 36)
    score += (clarity_level - 3) * 6
    return max(0, min(100, score))

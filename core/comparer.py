"""
비교 로직: 두 문서의 단락을 정렬하고 단어 단위 diff를 수행합니다.
"""

import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from enum import Enum


class DiffType(str, Enum):
    UNCHANGED = "unchanged"
    DELETED = "deleted"
    ADDED = "added"


@dataclass
class DiffToken:
    type: DiffType
    text: str


def word_tokenize(text: str) -> list[str]:
    """텍스트를 단어와 공백으로 분리"""
    return re.findall(r"\S+|\s+", text)


def diff_words(orig_text: str, mod_text: str) -> list[DiffToken]:
    """두 텍스트를 단어 단위로 비교하여 DiffToken 리스트 반환."""
    if orig_text == mod_text:
        if orig_text:
            return [DiffToken(DiffType.UNCHANGED, orig_text)]
        return []

    orig_words = word_tokenize(orig_text)
    mod_words = word_tokenize(mod_text)
    matcher = SequenceMatcher(None, orig_words, mod_words)
    result: list[DiffToken] = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            result.append(DiffToken(DiffType.UNCHANGED, "".join(orig_words[i1:i2])))
        elif tag == "delete":
            result.append(DiffToken(DiffType.DELETED, "".join(orig_words[i1:i2])))
        elif tag == "insert":
            result.append(DiffToken(DiffType.ADDED, "".join(mod_words[j1:j2])))
        elif tag == "replace":
            result.append(DiffToken(DiffType.DELETED, "".join(orig_words[i1:i2])))
            result.append(DiffToken(DiffType.ADDED, "".join(mod_words[j1:j2])))

    return result


def _fast_similarity(a: str, b: str) -> float:
    """빠른 유사도 계산: 짧은 서명으로 먼저 필터링"""
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    sig_len = min(100, len(a), len(b))
    quick = SequenceMatcher(None, a[:sig_len], b[:sig_len]).ratio()
    if quick < 0.15:
        return quick
    return SequenceMatcher(None, a, b).ratio()


def align_paragraphs(
    orig_texts: list[str], mod_texts: list[str]
) -> list[tuple[int | None, int | None]]:
    """
    단락 텍스트 리스트를 정렬하여 (orig_idx, mod_idx) 쌍 반환.
    윈도우 기반 DP로 속도와 정확도 균형.
    """
    n, m = len(orig_texts), len(mod_texts)
    if n == 0:
        return [(None, j) for j in range(m)]
    if m == 0:
        return [(i, None) for i in range(n)]

    SIM_THRESHOLD = 0.35
    WINDOW = 30  # 앞뒤로 최대 30단락까지 탐색

    # DP 테이블 (메모리 최적화: 2행만 사용)
    INF = float("-inf")
    prev = [0.0] * (m + 1)
    curr = [0.0] * (m + 1)
    # choice 테이블은 전체 필요
    choice = [[""] * (m + 1) for _ in range(n + 1)]

    # 유사도 캐시 (윈도우 내만)
    sim_cache: dict[tuple[int, int], float] = {}

    def get_sim(i: int, j: int) -> float:
        key = (i, j)
        if key not in sim_cache:
            sim_cache[key] = _fast_similarity(orig_texts[i], mod_texts[j])
        return sim_cache[key]

    # 역방향 DP
    dp = [[0.0] * (m + 1) for _ in range(n + 1)]

    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            opt_skip_o = dp[i + 1][j]
            opt_skip_m = dp[i][j + 1]

            # 윈도우 체크: 대응 위치에서 너무 벗어나면 매칭 시도 안함
            expected_j = int(j * n / m) if m > 0 else 0
            in_window = abs(i - (j * n / m if m > 0 else 0)) < WINDOW

            opt_match = INF
            if in_window or orig_texts[i] == mod_texts[j]:
                sim = get_sim(i, j)
                if orig_texts[i] == mod_texts[j]:
                    opt_match = dp[i + 1][j + 1] + 2.0
                elif sim >= SIM_THRESHOLD:
                    opt_match = dp[i + 1][j + 1] + sim

            best = max(opt_skip_o, opt_skip_m, opt_match)
            dp[i][j] = best
            if opt_match != INF and best == opt_match:
                choice[i][j] = "match"
            elif opt_skip_m >= opt_skip_o:
                choice[i][j] = "skip_m"
            else:
                choice[i][j] = "skip_o"

    # 역추적
    pairs: list[tuple[int | None, int | None]] = []
    i, j = 0, 0
    while i < n or j < m:
        if i >= n:
            pairs.append((None, j))
            j += 1
        elif j >= m:
            pairs.append((i, None))
            i += 1
        elif choice[i][j] == "match":
            pairs.append((i, j))
            i += 1
            j += 1
        elif choice[i][j] == "skip_o":
            pairs.append((i, None))
            i += 1
        else:
            pairs.append((None, j))
            j += 1

    return pairs

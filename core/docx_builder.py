"""
비교본 문서 생성: 수정본을 기반으로 삭제는 취소선, 추가는 지정 색상으로 표시.
핵심: 수정본의 docx 패키지를 그대로 복사해 쓰므로 표/그림/서식이 완벽히 보존됨.
"""

import copy
from dataclasses import dataclass
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from lxml import etree

from .comparer import DiffToken, DiffType, diff_words, align_paragraphs


@dataclass
class CompareOptions:
    """비교 옵션"""
    deleted_mode: str = "strike"  # "strike": 취소선 표시, "hide": 삭제 텍스트 완전 제거
    deleted_color: str = ""       # 빈 문자열이면 색상 변경 안 함
    added_color: str = "0000FF"   # 추가된 텍스트 색상 (기본: 파란색)


def _get_body_elements(doc: Document) -> list[etree._Element]:
    """문서 body의 자식 요소 리스트 반환 (sectPr 제외)."""
    return [
        child for child in doc.element.body
        if etree.QName(child.tag).localname != "sectPr"
    ]


def _element_tag(el: etree._Element) -> str:
    return etree.QName(el.tag).localname


def _get_paragraph_text(el: etree._Element) -> str:
    """paragraph XML 요소에서 텍스트 추출"""
    return "".join(t.text for t in el.iter(qn("w:t")) if t.text)


def _get_first_run_rpr(el: etree._Element) -> etree._Element | None:
    """단락에서 첫 번째 run의 rPr 반환"""
    for r in el.iter(qn("w:r")):
        rpr = r.find(qn("w:rPr"))
        if rpr is not None:
            return rpr
    return None


def _make_run(
    text: str,
    rpr_source: etree._Element | None,
    add_strike: bool = False,
    color_hex: str = "",
) -> etree._Element:
    """w:r 요소 생성. rpr_source 서식 복사 + 취소선/색상 옵션 적용."""
    r = etree.Element(qn("w:r"))

    if rpr_source is not None:
        new_rpr = copy.deepcopy(rpr_source)
    else:
        new_rpr = etree.Element(qn("w:rPr"))

    if add_strike:
        if new_rpr.find(qn("w:strike")) is None:
            etree.SubElement(new_rpr, qn("w:strike"))

    if color_hex:
        old_color = new_rpr.find(qn("w:color"))
        if old_color is not None:
            new_rpr.remove(old_color)
        color_el = etree.SubElement(new_rpr, qn("w:color"))
        color_el.set(qn("w:val"), color_hex)

    r.append(new_rpr)
    t = etree.SubElement(r, qn("w:t"))
    t.text = text
    t.set(qn("xml:space"), "preserve")
    return r


def _build_diff_paragraph(
    orig_p_el: etree._Element | None,
    mod_p_el: etree._Element | None,
    options: CompareOptions,
) -> etree._Element | None:
    """원본/수정본 단락 쌍으로부터 비교 단락 XML 생성."""
    base_el = mod_p_el if mod_p_el is not None else orig_p_el

    new_p = copy.deepcopy(base_el)
    for child in list(new_p):
        if _element_tag(child) != "pPr":
            new_p.remove(child)

    orig_text = _get_paragraph_text(orig_p_el) if orig_p_el is not None else ""
    mod_text = _get_paragraph_text(mod_p_el) if mod_p_el is not None else ""

    orig_rpr = _get_first_run_rpr(orig_p_el) if orig_p_el is not None else None
    mod_rpr = _get_first_run_rpr(mod_p_el) if mod_p_el is not None else None
    base_rpr = mod_rpr if mod_rpr is not None else orig_rpr

    # 전체 삭제
    if mod_p_el is None and orig_p_el is not None:
        if options.deleted_mode == "hide":
            return None
        run = _make_run(
            orig_text,
            orig_rpr,
            add_strike=True,
            color_hex=options.deleted_color,
        )
        new_p.append(run)
        return new_p

    # 전체 추가
    if orig_p_el is None and mod_p_el is not None:
        run = _make_run(mod_text, mod_rpr, color_hex=options.added_color)
        new_p.append(run)
        return new_p

    # 동일
    if orig_text == mod_text:
        return copy.deepcopy(mod_p_el)

    # diff
    tokens = diff_words(orig_text, mod_text)
    for token in tokens:
        if token.type == DiffType.UNCHANGED:
            run = _make_run(token.text, base_rpr)
            new_p.append(run)
        elif token.type == DiffType.DELETED:
            if options.deleted_mode == "hide":
                continue
            run = _make_run(
                token.text,
                orig_rpr if orig_rpr is not None else base_rpr,
                add_strike=True,
                color_hex=options.deleted_color,
            )
            new_p.append(run)
        elif token.type == DiffType.ADDED:
            run = _make_run(
                token.text,
                mod_rpr if mod_rpr is not None else base_rpr,
                color_hex=options.added_color,
            )
            new_p.append(run)

    return new_p


def build_comparison_document(
    original_path: str | Path,
    modified_path: str | Path,
    output_path: str | Path,
    options: CompareOptions | None = None,
    progress_callback=None,
) -> None:
    """
    원본과 수정본을 비교하여 비교본 .docx를 생성합니다.

    전략:
    - 수정본 문서의 docx 패키지를 그대로 복사 (표/그림/스타일/관계 모두 보존)
    - body 내용만 비교 결과로 교체
    """
    if options is None:
        options = CompareOptions()

    orig_doc = Document(original_path)
    mod_doc = Document(modified_path)

    out_doc = Document(modified_path)
    out_body = out_doc.element.body

    sect_pr = out_body.find(qn("w:sectPr"))
    sect_pr_copy = copy.deepcopy(sect_pr) if sect_pr is not None else None

    for child in list(out_body):
        out_body.remove(child)

    orig_elements = _get_body_elements(orig_doc)
    mod_elements = _get_body_elements(mod_doc)

    orig_para_indices: list[int] = []
    orig_para_texts: list[str] = []
    mod_para_indices: list[int] = []
    mod_para_texts: list[str] = []

    for i, el in enumerate(orig_elements):
        if _element_tag(el) == "p":
            orig_para_indices.append(i)
            orig_para_texts.append(_get_paragraph_text(el))

    for j, el in enumerate(mod_elements):
        if _element_tag(el) == "p":
            mod_para_indices.append(j)
            mod_para_texts.append(_get_paragraph_text(el))

    para_pairs = align_paragraphs(orig_para_texts, mod_para_texts)

    mod_para_idx_to_pair: dict[int, tuple[int | None, int | None]] = {}
    for oi, mi in para_pairs:
        if mi is not None:
            real_mi = mod_para_indices[mi]
            mod_para_idx_to_pair[real_mi] = (oi, mi)

    deleted_orig_pairs = sorted(
        [(oi, None) for oi, mi in para_pairs if mi is None and oi is not None],
        key=lambda x: x[0],
    )

    total_steps = len(mod_elements) + len(deleted_orig_pairs)
    step = 0

    result_elements: list[etree._Element] = []
    deleted_iter = iter(deleted_orig_pairs)
    next_deleted = next(deleted_iter, None)

    for mod_idx, mod_el in enumerate(mod_elements):
        tag = _element_tag(mod_el)

        if mod_idx in mod_para_idx_to_pair:
            oi, mi = mod_para_idx_to_pair[mod_idx]
            if oi is not None:
                real_oi = orig_para_indices[oi]
                while next_deleted is not None:
                    del_oi = next_deleted[0]
                    real_del_oi = orig_para_indices[del_oi]
                    if real_del_oi <= real_oi:
                        del_p = _build_diff_paragraph(
                            orig_elements[real_del_oi], None, options
                        )
                        if del_p is not None:
                            result_elements.append(del_p)
                        next_deleted = next(deleted_iter, None)
                        step += 1
                    else:
                        break

        if tag == "p":
            if mod_idx in mod_para_idx_to_pair:
                oi, mi = mod_para_idx_to_pair[mod_idx]
                orig_el = orig_elements[orig_para_indices[oi]] if oi is not None else None
                diff_p = _build_diff_paragraph(orig_el, mod_el, options)
                if diff_p is not None:
                    result_elements.append(diff_p)
            else:
                mod_text = _get_paragraph_text(mod_el)
                if mod_text.strip():
                    diff_p = _build_diff_paragraph(None, mod_el, options)
                    if diff_p is not None:
                        result_elements.append(diff_p)
                else:
                    result_elements.append(copy.deepcopy(mod_el))
        else:
            result_elements.append(copy.deepcopy(mod_el))

        step += 1
        if progress_callback and total_steps > 0:
            progress_callback(step / total_steps)

    while next_deleted is not None:
        del_oi = next_deleted[0]
        real_del_oi = orig_para_indices[del_oi]
        del_p = _build_diff_paragraph(orig_elements[real_del_oi], None, options)
        if del_p is not None:
            result_elements.append(del_p)
        next_deleted = next(deleted_iter, None)
        step += 1

    for el in result_elements:
        out_body.append(el)

    if sect_pr_copy is not None:
        out_body.append(sect_pr_copy)

    if progress_callback:
        progress_callback(1.0)

    out_doc.save(output_path)

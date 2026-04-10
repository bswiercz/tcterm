from PyQt6.QtGui import QBrush, QColor, QTextCharFormat, QTextCursor
from PyQt6.QtWidgets import QTextEdit

def apply_highlighting_to_new_lines(
    document,
    line_count: int,
    highlight_rules: list[dict],
    match_counts: dict,
) -> None:
    block = document.lastBlock()
    for _ in range(line_count):
        if not block.isValid():
            break
        _highlight_block(block, highlight_rules, match_counts)
        block = block.previous()

def reapply_all_highlighting(
    log_display: QTextEdit,
    highlight_rules: list[dict],
    match_counts: dict,
) -> None:
    match_counts.clear()

    text = log_display.toPlainText()
    log_display.clear()
    log_display.insertPlainText(text)

    document = log_display.document()
    block = document.firstBlock()
    while block.isValid():
        _highlight_block(block, highlight_rules, match_counts)
        block = block.next()

def collect_positions(document, search_term: str) -> list[tuple[int, int]]:
    """
    Return a list of ``(block_number, char_position)`` tuples for every
    occurrence of ``search_term`` (case-insensitive) in ``document``.
    """
    positions: list[tuple[int, int]] = []
    block = document.firstBlock()
    block_num = 0
    while block.isValid():
        text_lower = block.text().lower()
        pos = 0
        while (pos := text_lower.find(search_term, pos)) != -1:
            positions.append((block_num, pos))
            pos += len(search_term)
        block = block.next()
        block_num += 1
    return positions


def build_highlight_all_selections(
    document,
    search_text: str,
    color: QColor,
) -> list:
    selections = []
    fmt = QTextCharFormat()
    fmt.setBackground(QBrush(color))
    cursor = QTextCursor(document)
    while True:
        cursor = document.find(search_text, cursor)
        if cursor.isNull():
            break
        selection = QTextEdit.ExtraSelection()
        selection.format = fmt
        selection.cursor = cursor
        selections.append(selection)
    return selections


def find_next(
    document,
    search_text: str,
    start_position: int,
    color: QColor,
):
    found = document.find(search_text, start_position)
    if found.isNull():
        found = document.find(search_text, 0)
    if found.isNull():
        return None, None

    fmt = QTextCharFormat()
    fmt.setBackground(QBrush(color))
    selection = QTextEdit.ExtraSelection()
    selection.format = fmt
    selection.cursor = found
    return selection, found

def _highlight_block(block, highlight_rules: list[dict], match_counts: dict) -> None:
    text_lower = block.text().lower()
    for rule in highlight_rules:
        term = rule["text"]
        if not term:
            continue
        pos = 0
        while (pos := text_lower.find(term, pos)) != -1:
            match_counts[term] = match_counts.get(term, 0) + 1
            fmt = QTextCharFormat()
            fmt.setBackground(QBrush(rule["color"]))
            cursor = QTextCursor(block)
            cursor.setPosition(block.position() + pos)
            cursor.setPosition(
                block.position() + pos + len(term),
                QTextCursor.MoveMode.KeepAnchor,
            )
            cursor.mergeCharFormat(fmt)
            pos += len(term)

"""固定话术模板 - 零 LLM token 消耗."""

GREETING = (
    "你好！我是电子书助手 📚\n"
    "请直接告诉我你想找的书：\n"
    "• 书名（必填）\n"
    "• 作者\n"
    "• 版本/第几版\n"
    "• ISBN 或出版社\n\n"
    "信息越详细，匹配越快。不知道书名也可以描述内容，我帮你找～"
)

SEARCHING_HINT = "收到，正在帮你检索，请稍等…"

NOT_FOUND = (
    "抱歉，暂时没找到匹配的书籍。\n"
    "建议：\n"
    "1. 补充作者或版本信息\n"
    "2. 试试英文原名\n"
    "3. 提供 ISBN 编号\n"
    "重新描述一下，我继续帮你找～"
)

def format_book_card(book: dict, index: int = 1) -> str:
    """格式化单本书籍信息卡片."""
    lines = [f"📖 候选 {index}：《{book.get('title', '未知')}》"]
    if book.get("authors"):
        lines.append(f"作者：{book['authors']}")
    if book.get("edition"):
        lines.append(f"版本：{book['edition']}")
    if book.get("publisher"):
        lines.append(f"出版社：{book['publisher']}")
    if book.get("year"):
        lines.append(f"年份：{book['year']}")
    if book.get("isbn"):
        lines.append(f"ISBN：{book['isbn']}")
    if book.get("pages"):
        lines.append(f"页数：{book['pages']}页")
    return "\n".join(lines)


def format_confirm_prompt(book: dict) -> str:
    """确认购买提示."""
    title = book.get("title", "该书")
    return (
        f"{format_book_card(book)}\n\n"
        f"❓ 这是你要的《{title}》吗？\n"
        f"回复「是」立即发货，回复「不是」重新描述。\n"
        f"确认后无特殊原因不退款。"
    )


def format_top5_list(books: list[dict]) -> str:
    """展示 Top5 候选列表."""
    lines = ["找到以下候选，请回复序号（如 1）或重新描述："]
    for i, b in enumerate(books[:5], 1):
        authors = b.get("authors", "")
        lines.append(f"  {i}. 《{b.get('title', '')}》{f' - {authors}' if authors else ''}")
    return "\n".join(lines)


DELIVERING = "好的，正在为你准备 PDF，请稍候…"

DELIVERED = (
    "✅ 已发货！PDF 已发送。\n"
    "请在闲鱼确认收货，有问题随时找我～"
)

RECEIPT_REMINDER = "亲，PDF 已发送，麻烦在闲鱼点一下「确认收货」哦，谢谢～"

SESSION_EXPIRED = (
    "会话已过期，之前的记录已清除。\n"
    + GREETING
)

DENY_RETRY = "好的，请重新描述你要找的书（书名+作者+版本越详细越好）："

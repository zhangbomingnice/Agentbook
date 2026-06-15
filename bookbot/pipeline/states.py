"""对话状态机定义."""

from enum import Enum


class ConversationState(str, Enum):
    NEW = "new"                       # 新会话，待发问候
    WAITING_QUERY = "waiting_query"   # 等待买家描述书籍
    SEARCHING = "searching"           # 检索中
    CONFIRMING = "confirming"         # 已展示书籍，等待买家确认
    DELIVERING = "delivering"         # 买家确认，正在找书/发PDF
    AWAITING_RECEIPT = "awaiting_receipt"  # 已发货，等确认收货
    CLOSED = "closed"                 # 会话结束


# 买家确认/否认的关键词
CONFIRM_WORDS = {"是", "对", "确认", "没错", "就是这个", "好的", "ok", "yes", "要买", "下单", "发吧"}
DENY_WORDS = {"不是", "不对", "错了", "换一个", "重新", "no", "再找找"}

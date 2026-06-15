"""Pricing engine - dynamic pricing based on book type, market psychology, and economics."""

import re
from dataclasses import dataclass
from enum import Enum
from bookbot.utils.helpers import extract_isbn, normalize_query


class BookCategory(Enum):
    TEXTBOOK = "textbook"           # 教材/教辅
    ACADEMIC = "academic"           # 学术专著
    TECH = "tech"                   # 技术/编程
    BUSINESS = "business"           # 经管/商业
    FICTION = "fiction"             # 小说/文学
    RARE = "rare"                   # 绝版/稀缺
    CHILDREN = "children"           # 童书
    GENERAL = "general"             # 通用


@dataclass
class PriceResult:
    base_price: float
    category: BookCategory
    final_price: float
    reasoning: str


# Keyword-based category detection
_CATEGORY_KEYWORDS = {
    BookCategory.TEXTBOOK: [
        "教材", "textbook", "text book", "高等数学", "线性代数", "概率论",
        "大学英语", "physics", "chemistry", "biology", "有机化学", "无机化学",
        "数据结构", "算法", "操作系统", "计算机网络", "计算机组成",
        "宏观经济学", "微观经济学", "会计", "财务", "民法", "刑法",
        "医学", "解剖", "生理", "病理",
    ],
    BookCategory.ACADEMIC: [
        "学术", "research", "journal", "文献", "专著", "monograph",
        " dissertation", "thesis", "review", "advances in",
    ],
    BookCategory.TECH: [
        "programming", "python", "java", "c++", "javascript", "react",
        "machine learning", "deep learning", "ai", "docker", "kubernetes",
        "代码", "编程", "开发", "算法导论", "设计模式", "clean code",
        "python编程", "flask", "django", "pytorch", "tensorflow",
    ],
    BookCategory.BUSINESS: [
        "business", "management", "marketing", "finance", "economics",
        "创业", "投资", "理财", "管理", "营销", "商业", "股权",
        "巴菲特", "穷爸爸", "富爸爸",
    ],
    BookCategory.FICTION: [
        "novel", "fiction", "story", "tale", "fantasy", "romance",
        "小说", "文学", "散文", "诗歌", "科幻", "悬疑", "推理",
        "哈利波特", "三体", "围城", "活着",
    ],
    BookCategory.RARE: [
        "绝版", "out of print", "rare", "vintage", "first edition",
        "初版", "签名", "限量",
    ],
    BookCategory.CHILDREN: [
        "children", "kids", "picture book", "童话", "绘本", "儿童",
    ],
}


class PricingEngine:
    """
    Dynamic pricing engine grounded in:
    - Charm pricing psychology (ending in .9)
    - Price anchoring & reference pricing
    - Category-based willingness to pay
    """

    # Base prices by category (empirically informed)
    BASE_PRICES = {
        BookCategory.TEXTBOOK: 12.9,
        BookCategory.ACADEMIC: 15.9,
        BookCategory.TECH: 14.9,
        BookCategory.BUSINESS: 10.9,
        BookCategory.FICTION: 6.9,
        BookCategory.RARE: 25.9,
        BookCategory.CHILDREN: 5.9,
        BookCategory.GENERAL: 9.9,
    }

    # Quantity discount (buyer bought before)
    LOYALTY_DISCOUNT = 0.8  # 20% off for repeat buyers

    def __init__(self):
        pass

    def price(self, title: str, authors: list[str] = None,
              isbn: str = "", pages: int = 0,
              buyer_id: str = None, memory=None) -> PriceResult:
        """Calculate price for a book."""

        category = self._detect_category(title, authors if authors else [])

        base = self.BASE_PRICES[category]
        price = base

        # Page count adjustment (thicker books = more value)
        if pages > 500:
            price += 3.0
        elif pages > 300:
            price += 1.5
        elif pages < 50 and pages > 0:
            price -= 1.0

        # Apply charm pricing (always ends in .9)
        price = self._charm_price(price)

        # Loyalty discount
        discount_note = ""
        if memory and buyer_id:
            profile = memory.get_buyer(buyer_id)
            if profile.query_count >= 3:
                price = round(price * self.LOYALTY_DISCOUNT, 1)
                discount_note = " (老客户优惠)"

        reasoning = (
            f"Category: {category.value}, base ¥{base:.1f}, "
            f"pages: {pages}, final: ¥{price:.1f}{discount_note}"
        )

        return PriceResult(
            base_price=base,
            category=category,
            final_price=price,
            reasoning=reasoning,
        )

    def quick_price(self, title: str) -> float:
        """One-liner price estimate for quick filtering."""
        category = self._detect_category(title, [])
        return self.BASE_PRICES.get(category, 9.9)

    def _detect_category(self, title: str, authors: list[str]) -> BookCategory:
        """Detect book category from title and author names."""
        combined = normalize_query(title) + " " + " ".join(authors).lower()
        combined_lower = combined.lower()

        for category, keywords in _CATEGORY_KEYWORDS.items():
            for kw in keywords:
                if kw.lower() in combined_lower:
                    return category

        return BookCategory.GENERAL

    @staticmethod
    def _charm_price(price: float) -> float:
        """Apply charm pricing: target .9 endings with psychological anchors."""
        # Snap to nearest .9
        import math
        return math.floor(price) + 0.9

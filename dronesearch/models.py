from dataclasses import dataclass, asdict

CATEGORIES = ("이론", "법령", "기출")


@dataclass
class Result:
    title: str
    url: str          # 웹 주소 (없으면 빈 문자열)
    source: str       # 출처 기관/사이트
    category: str     # 이론 / 법령 / 기출
    summary: str
    score: float = 0.0
    origin: str = "catalog"  # catalog | law-api | link

    def to_dict(self):
        return asdict(self)

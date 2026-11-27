# tests/test_image_dispatch.py
"""图类分类引擎：规则表顺序/互斥 + 数量解析 + handler 注入 + 骨架默认。"""
import io
from contextlib import redirect_stdout

from travel import image_dispatch as d


class TestParseCount:
    def test_digit(self):
        assert d.parse_count("来3张") == 3

    def test_chinese_numeral(self):
        assert d.parse_count("两张") == 2

    def test_ji_means_three(self):
        assert d.parse_count("几张") == 3

    def test_default_one(self):
        assert d.parse_count("来一张照片吧") == 1

    def test_cap_nine(self):
        assert d.parse_count("来12张") == 9


class TestClassify:
    def test_persona_library_first(self):
        r = d.classify("找几张素材库的视频")
        assert r.intent == "persona" and r.count == 3

    def test_album(self):
        assert d.classify("翻相册").intent == "album"

    def test_find_photo_not_persona(self):
        assert d.classify("找照片").intent == "album"

    def test_find_photo_with_persona_not_album(self):
        r = d.classify("找真人照片")
        assert r.intent == "persona"  # 真人照片直发优先于相册

    def test_model(self):
        assert d.classify("抓张模特图").intent == "model"

    def test_portrait(self):
        assert d.classify("给我看官方肖像").intent == "portrait"

    def test_real_selfie(self):
        assert d.classify("拍真人").intent == "real_selfie"

    def test_real_selfie_with_video_rejected(self):
        r = d.classify("拍真人视频")
        assert r.video is True

    def test_selfie(self):
        assert d.classify("来张自拍").intent == "selfie"

    def test_selfie_with_video_rejected(self):
        r = d.classify("拍个视频")
        assert r.intent == "selfie" and r.video is True

    def test_no_match_returns_none(self):
        assert d.classify("今天天气怎么样") is None


class TestDispatch:
    def test_no_handler_prints_intent(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = d.dispatch("来张自拍")
        assert rc == 0
        assert "INTENT: selfie" in buf.getvalue()

    def test_injected_handler_called(self):
        seen = {}

        def handler(res):
            seen["intent"] = res.intent
            seen["count"] = res.count
            return 7

        rc = d.dispatch("素材库来3张", handlers={"persona": handler})
        assert rc == 7
        assert seen == {"intent": "persona", "count": 3}

    def test_no_match_returns_1(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = d.dispatch("今天天气怎么样")
        assert rc == 1

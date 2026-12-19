"""Bilingual intent prototypes, embedded locally. No amounts or business data are learned."""

import hashlib

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from .store import ROOT

WEIGHTS = {
    "model_qint8_avx512_vnni.onnx": "dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88",
    "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
}
EXAMPLES = {
    "overview": "Business performance this month|Give me a business update|How is the shop doing?|تقرير عام عن أداء المنشأة|وش صار بالمحل هالشهر|كيف وضع الشركة|وش أخبار مشروعي|أعطني ملخص أداء متجري|إيش صار مع المشروع هذا الشهر",
    "profit": "كم صافي المكسب|Am I making a profit or a loss?|Net profit|What did I earn?|What is my bottom line?|Net margin|كم كان ربحي|ربحنا ولا خسرنا|هل المتجر يخسر|كم أرباح المشروع|هامش الربح|صافي الربح",
    "sales": "Revenue|sales this month|Show me sales income|الإيرادات|كم الدخل من المبيعات|كم دخلنا هالشهر|قد إيش بعنا|كم بلغت مبيعاتنا|إجمالي قيمة المبيعات",
    "cost": "expenses|Top spending category|Highest cost categories|List the biggest costs|Show spending breakdown|Biggest expense type|Why did costs rise?|What drove higher expenses?|المصروفات|ليش زادت تكاليفنا|وين راح أكثر الصرف|إيش أكثر بند صرفنا عليه|وش سبب زيادة المصاريف",
    "cash": "Cash balance|How much money do I have?|explain cash flow|Liquidity and cash on hand|كم الفلوس الموجودة|كم معي كاش|اشرح التدفقات النقدية|السيولة|وش وضع الكاش|الرصيد النقدي",
    "compare": "Compare reporting periods|Compared to last month?|Show changes versus the prior period|قارن مع الشهر السابق|طيب بالمقارنة مع الشهر الماضي|كيف هالشهر مقارنة باللي قبله",
    "budget": "Remaining amount to hit the target|Budget variance|How far am I from my goal|كم ينقصني للوصول للهدف|هل حققنا أهدافنا|الميزانية",
    "improve": "Ways to improve profit|How can I improve margins|كيف أرفع الربح|كيف نزيد أرباح المنشأة|نصائح لتحسين الربحية",
    "hire": "Hire a new employee at a salary of 4000|Can we afford another worker?|تكلفة تعيين موظف جديد|هل أقدر أوظف شخص براتب ٣٠٠٠|هل نقدر نوظف",
    "priceChange": "What if I raise my prices by 5 percent|Cut prices by 15%|لو زدنا السعر ٥٪|لو خفضت الأسعار عشرة بالمية",
    "volumeChange": "What if sales fall by 10%|Increase sales volume by 20%|Effect of a 10 percent drop in demand|تراجع المبيعات بنسبة ١٠٪|لو انخفضت المبيعات ٣٠٪|لو زادت المبيعات",
    "branch": "Can we open a new branch|Expand into another location|Afford a second store location|هل أفتح فرع جديد|افتتاح فرع إضافي",
    "breakEven": "Break even sales|When do we cover our costs?|كم مبيعات التعادل|مبيعات تغطي كل المصاريف|حساب نقطة التعادل",
    "ratios": "financial ratios|return on assets|debt to equity|نسب مالية|العائد على الأصول",
    "alerts": "Financial risks and warnings|تنبيهات مالية|المخاطر المالية",
    "health": "Business health score|درجة صحة المشروع|تقييم الصحة المالية",
    "statements": "Income statement|Financial statements|balance sheet|قائمة الدخل|المركز المالي|القوائم المالية",
    "transactions": "Transaction summary|Review transactions|ملخص المعاملات|سجل العمليات",
    "forecast": "Forecast next month cash|Projected liquidity|توقع السيولة القادمة|تنبؤ التدفقات النقدية",
    "pricing": "Calculate selling price|Product pricing|كيف أسعر المنتج|تسعير المنتجات",
    "investment": "Investment NPV and IRR|Return on investment|صافي القيمة الحالية|العائد على الاستثمار",
    "feasibility": "Feasibility of my startup|Evaluate business idea|دراسة جدوى|تقييم فكرة المشروع",
    "unknown": "Hello|weather|tell me a joke|what should I do|football|recipe|who are you|tell me something|make a payment|مرحبا|الطقس|هلا|كيف حالك|ما رأيك|بدون تفاصيل|مين أنت|أعطني وصفة|احكي نكتة",
}


class Encoder:
    def __init__(self):
        root = ROOT / "data/ai"
        for name, sha in WEIGHTS.items():
            with (root / name).open("rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != sha:
                    raise ValueError("Invalid asset")
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 4
        opts.inter_op_num_threads = 1
        self.model = ort.InferenceSession(
            str(root / next(iter(WEIGHTS))), opts, providers=["CPUExecutionProvider"]
        )
        self.tok = Tokenizer.from_file(str(root / "tokenizer.json"))
        self.tok.enable_padding(pad_id=1, pad_token="<pad>")
        self.tok.enable_truncation(max_length=160)
        self.labels, examples = zip(
            *[
                (k, text)
                for k, strings in EXAMPLES.items()
                for text in strings.split("|")
            ],
            strict=True,
        )
        self.matrix = np.concatenate(
            [self.embed(examples[i : i + 16])[0] for i in range(0, len(examples), 16)]
        )

    def embed(self, texts):
        tokens = self.tok.encode_batch(
            ["query: " + t.strip().rstrip("?؟") for t in texts]
        )
        ids = np.array([x.ids for x in tokens], dtype=np.int64)
        mask = np.array([x.attention_mask for x in tokens], dtype=np.int64)
        data = {
            "input_ids": ids,
            "attention_mask": mask,
            "token_type_ids": np.zeros_like(ids),
        }
        encoded = self.model.run(
            None, {x.name: data[x.name] for x in self.model.get_inputs()}
        )[0]
        pooled = (encoded * mask[:, :, None]).sum(axis=1)
        return pooled / np.linalg.norm(pooled, axis=1, keepdims=True), int(mask.sum())

    def predict(self, text, previous):
        vec, count = self.embed([text])
        scores = self.matrix @ vec[0]
        idx = int(scores.argmax())
        score = float(scores[idx])
        tool = self.labels[idx] if score >= 0.79 else "unknown"
        return {
            "tool": tool,
            "score": round(score, 4),
            "usage": {"total_tokens": count},
            "gpuCapable": False,
        }

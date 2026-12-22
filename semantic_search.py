"""Embedding Search offline dùng Latent Semantic Analysis trên riêng CSTT."""

from functools import lru_cache
from knowledge import words

# Chỉ bỏ nhiễu khi truy xuất. Dữ kiện được trích xuất từ câu gốc.
STOP = set(
    "toi la minh cua nguoi bi se khi cho tren co trong va o tai voi vi tu bao nhieu "
    "tien phat muc xe dieu khien ngay thang nam hoi nay thi nhu nao duong giao thong "
    "khong mot cac doan cach nay phai duoc theo den da di ma hoac dung dinh quy voi".split()
)


def tokens(value):
    return [t for t in words(value).split() if not t.isdigit() and t not in STOP]


@lru_cache(maxsize=2)
def build_index(corpus):
    import numpy as np
    from sklearn.decomposition import TruncatedSVD
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.preprocessing import normalize
    from threadpoolctl import threadpool_limits

    vectorizer = TfidfVectorizer(
        tokenizer=tokens,
        token_pattern=None,
        lowercase=False,
        ngram_range=(1, 2),
        sublinear_tf=True,
    )
    matrix = vectorizer.fit_transform([text for _, text in corpus])
    svd = TruncatedSVD(n_components=min(128, min(matrix.shape) - 1), random_state=217)
    with threadpool_limits(limits=1):
        svd.fit(matrix)
        vectors = normalize(svd.transform(matrix))
    anchors = [set(tokens(s)) for _, s in corpus]

    # Normalize once so the dot product is Cosine Similarity.
    def search(query, top_k=5):
        terms = set(tokens(query))
        if len(terms) < 2:
            return []
        v = vectorizer.transform([query])
        if not v.nnz:
            return []
        sims = vectors @ normalize(svd.transform(v))[0]
        return [
            (corpus[i][0], float(sims[i]))
            for i in np.argsort(-sims, kind="stable")
            if sims[i] >= 0.48 and len(terms & anchors[i]) >= 2
        ][:top_k]

    return search

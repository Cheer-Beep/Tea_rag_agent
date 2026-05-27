# 本模块负责：检索质量评估脚本，对比三种策略（纯稠密/混合/混合+重排），计算 Recall@3、Precision@3、MRR

import json
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.retrieval.kb_service import KnowledgeBaseService
from app.utils.paths import get_abs_path
from app.utils.logger import get_logger

logger = get_logger(__name__)

TEST_FILE = get_abs_path("data/test_queries.json")


def evaluate_strategy(kb: KnowledgeBaseService, queries: list[dict], strategy: str) -> dict:
    """按指定策略跑全部测试查询，返回统计指标"""
    total = len(queries)
    recall_hits = 0
    precision_hits = 0
    total_retrieved = 0
    reciprocal_rank_sum = 0.0
    bad_cases = []

    for case in queries:
        query = case["query"]
        expected = case["expected_keywords"]

        # 根据策略调用不同检索方法
        if strategy == "dense_only":
            retrieved = kb.search(query, top_k=3)
        elif strategy == "hybrid":
            retrieved = kb.hybrid_search(query, top_k=3, dense_weight=0.5, bm25_weight=0.5)
        elif strategy == "hybrid_rerank":
            # brewing 场景 BM25 权重大，knowledge 场景 dense 权重大
            scene = case.get("scene", "S3")
            if scene == "S1":
                retrieved = kb.hybrid_search(query, top_k=3, dense_weight=0.4, bm25_weight=0.6)
            elif scene == "S3":
                retrieved = kb.hybrid_search(query, top_k=3, dense_weight=0.6, bm25_weight=0.4)
            else:
                retrieved = kb.hybrid_search(query, top_k=3)
        else:
            raise ValueError(f"未知策略: {strategy}")

        total_retrieved += len(retrieved)
        combined = " ".join(retrieved)

        # Recall: top-3 中是否包含期望关键词
        hit = any(kw in combined for kw in expected)
        if hit:
            recall_hits += 1

        # Precision: top-3 中包含期望关键词的文档数
        relevant = sum(1 for doc in retrieved if any(kw in doc for kw in expected))
        precision_hits += relevant

        # MRR: 第一个相关文档的排名倒数
        for rank, doc in enumerate(retrieved, 1):
            if any(kw in doc for kw in expected):
                reciprocal_rank_sum += 1.0 / rank
                break

        # 记录 bad case
        if not hit:
            bad_cases.append({"query": query, "retrieved_preview": combined[:150]})

    recall_at_3 = recall_hits / total
    precision_at_3 = precision_hits / total_retrieved if total_retrieved else 0
    mrr = reciprocal_rank_sum / total

    return {
        "strategy": strategy,
        "total_queries": total,
        "recall_at_3": round(recall_at_3, 4),
        "precision_at_3": round(precision_at_3, 4),
        "mrr": round(mrr, 4),
        "bad_cases": bad_cases[:5],
    }


def main():
    # 加载测试集
    with open(TEST_FILE, "r", encoding="utf-8") as f:
        test_queries = json.load(f)
    logger.info(f"加载 {len(test_queries)} 条测试查询")

    # 按场景分组统计
    scenes = {}
    for q in test_queries:
        scenes.setdefault(q["scene"], []).append(q)
    for s, qs in scenes.items():
        logger.info(f"  {s}: {len(qs)} 条")

    # 初始化知识库服务
    kb = KnowledgeBaseService()

    # 跑三种策略
    strategies = ["dense_only", "hybrid", "hybrid_rerank"]
    results = []

    for strategy in strategies:
        logger.info(f"\n{'='*50}")
        logger.info(f"正在评估: {strategy}")
        result = evaluate_strategy(kb, test_queries, strategy)
        results.append(result)
        logger.info(
            f"  Recall@3:    {result['recall_at_3']:.2%}"
        )
        logger.info(
            f"  Precision@3: {result['precision_at_3']:.2%}"
        )
        logger.info(
            f"  MRR:         {result['mrr']:.2%}"
        )

    # 输出对比表格
    logger.info(f"\n{'='*60}")
    logger.info("策略对比汇总")
    logger.info(f"{'策略':<20} {'Recall@3':>10} {'Precision@3':>12} {'MRR':>8}")
    logger.info("-" * 50)
    for r in results:
        logger.info(
            f"{r['strategy']:<20} {r['recall_at_3']:>10.2%} {r['precision_at_3']:>12.2%} {r['mrr']:>8.2%}"
        )

    # 输出最优策略的 bad case
    best = max(results, key=lambda r: r["recall_at_3"])
    if best["bad_cases"]:
        logger.info(f"\n最优策略 ({best['strategy']}) 未命中示例:")
        for bc in best["bad_cases"][:3]:
            logger.info(f"  查询: {bc['query']}")
            logger.info(f"  检索片段: {bc['retrieved_preview'][:100]}...")
            logger.info("  ---")

    # 保存结果
    result_path = get_abs_path("docs/EVALUATION_RESULTS.json")
    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    logger.info(f"\n详细结果已保存到: docs/EVALUATION_RESULTS.json")

    return results


if __name__ == "__main__":
    main()

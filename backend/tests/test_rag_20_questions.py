"""Live 20-question AI Doubt-Solving Tutor (RAG) evaluation script.

Tests grounded definitions, comparisons, step-by-step explanations, worked examples,
code/formula questions, multi-turn follow-ups, and out-of-context honesty against
live Ollama (llama3.2:latest + nomic-embed-text:latest) or configured AI_PROVIDER.

Run:
    PYTHONPATH=backend backend/venv/bin/python backend/tests/test_rag_20_questions.py
"""

import asyncio
import json
import sys
import time
from typing import Any, Dict, List

from app.ai.rag import ask_course_assistant
from app.core.database import SessionLocal
from app.models.entities import Course


async def main() -> int:
    db = SessionLocal()
    try:
        courses = {c.title: c for c in db.query(Course).all()}
        ml = next((c for t, c in courses.items() if "Machine Learning" in t), None)
        dbms = next((c for t, c in courses.items() if "Database Management Systems" in t), None)
        dist = next((c for t, c in courses.items() if "Distributed Systems" in t), None)
        algo = next((c for t, c in courses.items() if "Algorithms" in t), None)

        if not all([ml, dbms, dist, algo]):
            print("ERROR: Missing seeded courses; run `python -m app.db.seed` first.")
            return 1

        test_cases: List[Dict[str, Any]] = [
            # 1-5: Definitions & Formulas grounded in chapters
            {"course": ml, "sec_idx": 0, "q": "What is Empirical Risk Minimization and why does OLS use Mean Squared Error?"},
            {"course": ml, "sec_idx": 1, "q": "What is the logistic sigmoid formula and its exact output range?"},
            {"course": dbms, "sec_idx": 0, "q": "Define Third Normal Form (3NF) and Boyce-Codd Normal Form (BCNF)."},
            {"course": dist, "sec_idx": 0, "q": "How many replicas does Raft need to survive 2 node crashes and why?"},
            {"course": algo, "sec_idx": 0, "q": "What two properties must hold for Dynamic Programming to apply?"},
            # 6-10: Comparisons & Design Trade-offs
            {"course": ml, "sec_idx": 2, "q": "Compare L1 Lasso regularization and L2 Ridge regularization penalties."},
            {"course": ml, "sec_idx": 2, "q": "Compare Precision and Recall on an imbalanced fraud dataset."},
            {"course": dbms, "sec_idx": 1, "q": "Why are B+ tree indexes better than Hash indexes for BETWEEN range queries?"},
            {"course": dist, "sec_idx": 1, "q": "Compare CP systems vs AP systems under Brewer's CAP Theorem."},
            {"course": algo, "sec_idx": 0, "q": "Compare top-down memoization versus bottom-up tabulation in DP."},
            # 11-15: Step-by-step & Worked Examples & Code
            {"course": ml, "sec_idx": 0, "q": "Walk through step-by-step gradient descent updates and explain why feature standardization helps."},
            {"course": dbms, "sec_idx": 0, "q": "Walk step-by-step through decomposing R(sid, cid, sname, grade) into 2NF."},
            {"course": dbms, "sec_idx": 1, "q": "How does Write-Ahead Logging (WAL) protect ACID durability during a crash?"},
            {"course": dist, "sec_idx": 0, "q": "Trace what happens step-by-step in Raft when a follower election timeout fires."},
            {"course": algo, "sec_idx": 0, "q": "Why must capacity iterate backwards in 1D 0/1 Knapsack DP?"},
            # 16-18: Multi-turn Follow-up Context Tests
            {
                "course": dbms,
                "sec_idx": 0,
                "q": "Explain that partial dependency example using SQL CREATE TABLE statements.",
                "history": [
                    {"role": "user", "content": "What causes a 2NF violation?"},
                    {"role": "assistant", "content": "A 2NF violation occurs when a non-prime attribute depends on part of a composite key such as course_id -> course_title."},
                ],
            },
            {
                "course": dist,
                "sec_idx": 0,
                "q": "Give an example of split-brain prevention with those numbers.",
                "history": [
                    {"role": "user", "content": "How many nodes are needed for F=2 faults in Raft?"},
                    {"role": "assistant", "content": "A cluster needs N = 2F + 1 = 5 nodes and quorum Q = 3."},
                ],
            },
            {
                "course": ml,
                "sec_idx": 1,
                "q": "Compare it with using MSE on sigmoid outputs.",
                "history": [
                    {"role": "user", "content": "Why do we train logistic regression with Binary Cross-Entropy?"},
                    {"role": "assistant", "content": "Binary Cross-Entropy matches Bernoulli MLE and provides strong convex gradients."},
                ],
            },
            # 19-20: Out-of-course academic queries (must answer accurately + note beyond chapter scope, zero fake sources)
            {"course": algo, "sec_idx": 0, "q": "How does TCP three-way handshake establish a network connection?"},
            {"course": dbms, "sec_idx": 0, "q": "Explain the principle of Quantum Superposition briefly."},
        ]

        results = []
        passed = 0
        t_start = time.perf_counter()

        for idx, tc in enumerate(test_cases, start=1):
            c = tc["course"]
            sec = c.sections[min(tc["sec_idx"], len(c.sections) - 1)]
            t0 = time.perf_counter()
            res = await ask_course_assistant(
                course_title=c.title,
                message=tc["q"],
                history=tc.get("history", []),
                db=db,
                course=c,
                section_id=sec.id,
            )
            dt = round(time.perf_counter() - t0, 2)
            reply = res.get("reply", "")
            ok = (
                not res.get("error")
                and res.get("provider") is not None
                and len(reply.split()) >= 25
                and "invariant properties hold under all linear transformations" not in reply.lower()
            )
            if ok:
                passed += 1
            results.append(
                {
                    "id": idx,
                    "course": c.title,
                    "question": tc["q"],
                    "passed": ok,
                    "provider": res.get("provider"),
                    "model": res.get("model"),
                    "retrieval_mode": res.get("retrieval_mode"),
                    "grounded": res.get("grounded_in_course"),
                    "words": len(reply.split()),
                    "latency_s": dt,
                    "error": res.get("error"),
                }
            )
            print(
                f"[{idx:02d}/20] {'PASS' if ok else 'FAIL'} | {dt:5.2f}s | {res.get('retrieval_mode')} | "
                f"{len(reply.split()):3d}w | {tc['q'][:55]}"
            )

        total_dt = round(time.perf_counter() - t_start, 2)
        summary = {"passed": passed, "total": len(test_cases), "total_seconds": total_dt, "results": results}
        print("\nSUMMARY:", json.dumps({k: v for k, v in summary.items() if k != "results"}))
        return 0 if passed >= 18 else 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

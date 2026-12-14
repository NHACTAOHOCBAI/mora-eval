"""Shared default and Vietnamese Answer Relevancy scoring."""
import math

EMBEDDING = "text-embedding-3-small"
VI_SUFFIX = "\nWrite the generated question in Vietnamese."


def trace_vectors(embeddings):
    single, batch = embeddings.aembed_text, embeddings.aembed_texts
    vectors = {}

    async def record_single(text):
        value = await single(text)
        vectors["question"] = value
        return value

    async def record_batch(texts):
        value = await batch(texts)
        vectors["generated"] = value
        return value

    embeddings.aembed_text = record_single
    embeddings.aembed_texts = record_batch
    return vectors


class RelevanceMetrics:
    """Use Ragas scores directly and trace the same calls without extra embeddings."""

    def __init__(self, llm, embeddings):
        from ragas.metrics.collections import AnswerRelevancy

        self.metrics = {key: AnswerRelevancy(llm=llm, embeddings=embeddings)
                        for key in ("answerRelevancy", "answerRelevancyVi")}
        self.metrics["answerRelevancyVi"].prompt.instruction += VI_SUFFIX
        self.llm = llm
        self.embeddings = embeddings

    def config(self):
        return {name: dict(instruction=metric.prompt.instruction, strictness=metric.strictness,
                           embedding=EMBEDDING) for name, metric in self.metrics.items()}

    async def score(self, name, question, response):
        # The benchmark runs serially. Restore the client before other metrics run.
        generate = self.llm.agenerate
        single, batch = self.embeddings.aembed_text, self.embeddings.aembed_texts
        questions = []

        async def record(*args, **kwargs):
            result = await generate(*args, **kwargs)
            questions.append(result.model_dump(mode="json"))
            return result

        try:
            self.llm.agenerate = record
            vectors = trace_vectors(self.embeddings)
            result = await self.metrics[name].ascore(user_input=question, response=response)
        finally:
            self.llm.agenerate = generate
            self.embeddings.aembed_text = single
            self.embeddings.aembed_texts = batch
        return details(result, questions, vectors)


def details(result, questions, vectors):
    valid = [q for q in questions if q["question"]]
    if valid:
        import numpy as np
        original = np.asarray(vectors["question"]).flatten()
        for item, vector in zip(valid, vectors["generated"], strict=True):
            item["cosine"] = float(np.dot(original, vector) /
                                   (np.linalg.norm(original) * np.linalg.norm(vector)))
    score = float(result.value)
    if not math.isfinite(score) or any(not math.isfinite(q["cosine"]) for q in valid):
        raise ValueError("Non-finite similarity")
    return dict(score=score, questions=questions, unique=len({q["question"] for q in valid}),
                allNoncommittal=bool(valid) and all(q["noncommittal"] for q in valid))



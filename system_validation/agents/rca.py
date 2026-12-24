from ai_validation import verify
from system_validation.evidence import context_lines
def rca(state,infer,retriever):
    log=context_lines(state["records"])
    if infer is None or not log:
        return {"hypotheses":[],"retrieved_guidance":[]}
    guidance=retriever(log)
    return {"hypotheses":verify(log,infer(log,{"retrieved_guidance":guidance})),"retrieved_guidance":guidance}

"""A stand-in for GeminiClient that returns scripted answers. Used so agent tests run offline;
these tests check NIRNAY's logic around the model, not the model's own quality."""

from pydantic import BaseModel


class ScriptedLLM:
    def __init__(self, *answers: dict | BaseModel | Exception):
        self.answers = list(answers)
        self.prompts: list[str] = []

    def generate_structured(self, prompt, schema, *, system=None, temperature=0.1):
        self.prompts.append(prompt)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer if isinstance(answer, BaseModel) else schema.model_validate(answer)

    def generate_text(self, prompt, *, system=None, temperature=0.3):
        self.prompts.append(prompt)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return str(answer)

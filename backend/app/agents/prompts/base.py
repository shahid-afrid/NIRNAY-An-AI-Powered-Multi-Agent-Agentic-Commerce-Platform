"""Versioned prompt templates. Prompts live here, never inline in agent code."""

from dataclasses import dataclass
from string import Formatter


@dataclass(frozen=True)
class PromptTemplate:
    name: str
    version: str
    system: str
    template: str

    @property
    def fields(self) -> set[str]:
        return {f for _, f, _, _ in Formatter().parse(self.template) if f}

    def render(self, **values: str) -> str:
        missing = self.fields - values.keys()
        if missing:
            raise KeyError(f"Prompt {self.name} is missing values for: {sorted(missing)}")
        extra = values.keys() - self.fields
        if extra:
            raise KeyError(f"Prompt {self.name} got unexpected values: {sorted(extra)}")
        return self.template.format(**values)

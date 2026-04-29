from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Generic, TypeVar, List, Optional, Any, Dict

from .value_objects import TriggerCheckContext, TriggerResult, TriggerType


T = TypeVar('T')


class ISpecification(ABC, Generic[T]):
    
    @abstractmethod
    def is_satisfied_by(self, candidate: T) -> bool:
        pass
    
    def __and__(self, other: ISpecification[T]) -> ISpecification[T]:
        return AndSpecification(self, other)
    
    def __or__(self, other: ISpecification[T]) -> ISpecification[T]:
        return OrSpecification(self, other)
    
    def __invert__(self) -> ISpecification[T]:
        return NotSpecification(self)


@dataclass(frozen=True)
class AndSpecification(ISpecification[T]):
    left: ISpecification[T]
    right: ISpecification[T]
    
    def is_satisfied_by(self, candidate: T) -> bool:
        return self.left.is_satisfied_by(candidate) and self.right.is_satisfied_by(candidate)
    
    def __repr__(self) -> str:
        return f"({self.left} AND {self.right})"


@dataclass(frozen=True)
class OrSpecification(ISpecification[T]):
    left: ISpecification[T]
    right: ISpecification[T]
    
    def is_satisfied_by(self, candidate: T) -> bool:
        return self.left.is_satisfied_by(candidate) or self.right.is_satisfied_by(candidate)
    
    def __repr__(self) -> str:
        return f"({self.left} OR {self.right})"


@dataclass(frozen=True)
class NotSpecification(ISpecification[T]):
    spec: ISpecification[T]
    
    def is_satisfied_by(self, candidate: T) -> bool:
        return not self.spec.is_satisfied_by(candidate)
    
    def __repr__(self) -> str:
        return f"NOT ({self.spec})"


@dataclass(frozen=True)
class CompositeSpecification(ISpecification[T]):
    specifications: List[ISpecification[T]]
    operator: str = "AND"
    
    def __post_init__(self):
        if self.operator not in ("AND", "OR"):
            raise ValueError(f"不支持的组合操作符: {self.operator}")
    
    def is_satisfied_by(self, candidate: T) -> bool:
        if not self.specifications:
            return True
        
        if self.operator == "AND":
            return all(spec.is_satisfied_by(candidate) for spec in self.specifications)
        else:
            return any(spec.is_satisfied_by(candidate) for spec in self.specifications)
    
    def __repr__(self) -> str:
        op = " " + self.operator + " "
        return f"({op.join(repr(s) for s in self.specifications)})"


class ITriggerSpecification(ISpecification[TriggerCheckContext]):
    
    @abstractmethod
    def get_trigger_type(self) -> TriggerType:
        pass
    
    @abstractmethod
    def check_with_details(self, context: TriggerCheckContext) -> TriggerResult:
        pass
    
    def is_satisfied_by(self, candidate: TriggerCheckContext) -> bool:
        return self.check_with_details(candidate).is_satisfied


class SpecificationBuilder:
    
    @staticmethod
    def from_dict(spec_dict: Dict[str, Any]) -> ISpecification[TriggerCheckContext]:
        spec_type = spec_dict.get("type")
        
        if spec_type == "and":
            return AndSpecification(
                SpecificationBuilder.from_dict(spec_dict["left"]),
                SpecificationBuilder.from_dict(spec_dict["right"])
            )
        
        elif spec_type == "or":
            return OrSpecification(
                SpecificationBuilder.from_dict(spec_dict["left"]),
                SpecificationBuilder.from_dict(spec_dict["right"])
            )
        
        elif spec_type == "not":
            return NotSpecification(
                SpecificationBuilder.from_dict(spec_dict["spec"])
            )
        
        elif spec_type == "composite":
            specs = [
                SpecificationBuilder.from_dict(s) 
                for s in spec_dict.get("specifications", [])
            ]
            return CompositeSpecification(
                specifications=specs,
                operator=spec_dict.get("operator", "AND")
            )
        
        else:
            from domain.entities.trigger_condition import DateTrigger, LocationTrigger, WeatherTrigger, StepsTrigger
            
            trigger_config = spec_dict.get("config", {})
            trigger_type = spec_dict.get("trigger_type")
            
            if trigger_type == "date" or trigger_type == TriggerType.DATE:
                return DateTrigger.from_config(trigger_config)
            elif trigger_type == "location" or trigger_type == TriggerType.LOCATION:
                return LocationTrigger.from_config(trigger_config)
            elif trigger_type == "weather" or trigger_type == TriggerType.WEATHER:
                return WeatherTrigger.from_config(trigger_config)
            elif trigger_type == "steps" or trigger_type == TriggerType.STEPS:
                return StepsTrigger.from_config(trigger_config)
            else:
                raise ValueError(f"未知的规格类型: {spec_type}")
    
    @staticmethod
    def to_dict(spec: ISpecification[TriggerCheckContext]) -> Dict[str, Any]:
        if isinstance(spec, AndSpecification):
            return {
                "type": "and",
                "left": SpecificationBuilder.to_dict(spec.left),
                "right": SpecificationBuilder.to_dict(spec.right)
            }
        
        elif isinstance(spec, OrSpecification):
            return {
                "type": "or",
                "left": SpecificationBuilder.to_dict(spec.left),
                "right": SpecificationBuilder.to_dict(spec.right)
            }
        
        elif isinstance(spec, NotSpecification):
            return {
                "type": "not",
                "spec": SpecificationBuilder.to_dict(spec.spec)
            }
        
        elif isinstance(spec, CompositeSpecification):
            return {
                "type": "composite",
                "operator": spec.operator,
                "specifications": [
                    SpecificationBuilder.to_dict(s) for s in spec.specifications
                ]
            }
        
        elif isinstance(spec, ITriggerSpecification):
            return {
                "type": "trigger",
                "trigger_type": spec.get_trigger_type().value,
                "config": {}
            }
        
        else:
            raise ValueError(f"无法序列化的规格类型: {type(spec)}")

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.file_trace_inputs import FileTraceInputs
    from ..models.selected_value import SelectedValue


T = TypeVar("T", bound="FileTrace")


@_attrs_define
class FileTrace:
    """
    Attributes:
        generation (str):
        inputs (FileTraceInputs):
        values (list[SelectedValue]):
    """

    generation: str
    inputs: FileTraceInputs
    values: list[SelectedValue]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        generation = self.generation

        inputs = self.inputs.to_dict()

        values = []
        for values_item_data in self.values:
            values_item = values_item_data.to_dict()
            values.append(values_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "generation": generation,
                "inputs": inputs,
                "values": values,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.file_trace_inputs import FileTraceInputs
        from ..models.selected_value import SelectedValue

        d = dict(src_dict)
        generation = d.pop("generation")

        inputs = FileTraceInputs.from_dict(d.pop("inputs"))

        values = []
        _values = d.pop("values")
        for values_item_data in _values:
            values_item = SelectedValue.from_dict(values_item_data)

            values.append(values_item)

        file_trace = cls(
            generation=generation,
            inputs=inputs,
            values=values,
        )

        file_trace.additional_properties = d
        return file_trace

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties

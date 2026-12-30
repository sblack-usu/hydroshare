from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.generation_manifest_activity import GenerationManifestActivity
    from ..models.generation_manifest_inputs import GenerationManifestInputs
    from ..models.generation_manifest_output import GenerationManifestOutput
    from ..models.generation_manifest_policy import GenerationManifestPolicy
    from ..models.selected_value import SelectedValue


T = TypeVar("T", bound="GenerationManifest")


@_attrs_define
class GenerationManifest:
    """
    Attributes:
        generation (str):
        predecessor (None | str):
        inputs (GenerationManifestInputs):
        values (list[SelectedValue]):
        policy (GenerationManifestPolicy):
        output (GenerationManifestOutput):
        activity (GenerationManifestActivity):
    """

    generation: str
    predecessor: None | str
    inputs: GenerationManifestInputs
    values: list[SelectedValue]
    policy: GenerationManifestPolicy
    output: GenerationManifestOutput
    activity: GenerationManifestActivity
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        generation = self.generation

        predecessor: None | str
        predecessor = self.predecessor

        inputs = self.inputs.to_dict()

        values = []
        for values_item_data in self.values:
            values_item = values_item_data.to_dict()
            values.append(values_item)

        policy = self.policy.to_dict()

        output = self.output.to_dict()

        activity = self.activity.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "generation": generation,
                "predecessor": predecessor,
                "inputs": inputs,
                "values": values,
                "policy": policy,
                "output": output,
                "activity": activity,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.generation_manifest_activity import GenerationManifestActivity
        from ..models.generation_manifest_inputs import GenerationManifestInputs
        from ..models.generation_manifest_output import GenerationManifestOutput
        from ..models.generation_manifest_policy import GenerationManifestPolicy
        from ..models.selected_value import SelectedValue

        d = dict(src_dict)
        generation = d.pop("generation")

        def _parse_predecessor(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        predecessor = _parse_predecessor(d.pop("predecessor"))

        inputs = GenerationManifestInputs.from_dict(d.pop("inputs"))

        values = []
        _values = d.pop("values")
        for values_item_data in _values:
            values_item = SelectedValue.from_dict(values_item_data)

            values.append(values_item)

        policy = GenerationManifestPolicy.from_dict(d.pop("policy"))

        output = GenerationManifestOutput.from_dict(d.pop("output"))

        activity = GenerationManifestActivity.from_dict(d.pop("activity"))

        generation_manifest = cls(
            generation=generation,
            predecessor=predecessor,
            inputs=inputs,
            values=values,
            policy=policy,
            output=output,
            activity=activity,
        )

        generation_manifest.additional_properties = d
        return generation_manifest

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

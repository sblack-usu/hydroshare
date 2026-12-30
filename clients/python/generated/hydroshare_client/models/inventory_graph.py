from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.inventory_graph_graph_item import InventoryGraphGraphItem


T = TypeVar("T", bound="InventoryGraph")


@_attrs_define
class InventoryGraph:
    """
    Attributes:
        context (list[Any]):
        graph (list[InventoryGraphGraphItem]):
    """

    context: list[Any]
    graph: list[InventoryGraphGraphItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        context = self.context

        graph = []
        for graph_item_data in self.graph:
            graph_item = graph_item_data.to_dict()
            graph.append(graph_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "@context": context,
                "@graph": graph,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.inventory_graph_graph_item import InventoryGraphGraphItem

        d = dict(src_dict)
        context = cast(list[Any], d.pop("@context"))

        graph = []
        _graph = d.pop("@graph")
        for graph_item_data in _graph:
            graph_item = InventoryGraphGraphItem.from_dict(graph_item_data)

            graph.append(graph_item)

        inventory_graph = cls(
            context=context,
            graph=graph,
        )

        inventory_graph.additional_properties = d
        return inventory_graph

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

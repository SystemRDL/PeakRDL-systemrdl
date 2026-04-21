from typing import TYPE_CHECKING, Any, List, Optional, Type

from systemrdl.walker import RDLListener, RDLWalker
from systemrdl import rdltypes, node as rdlnode

from .definition_generator import DefinitionGenerator
from .stringify import stringify_rdl_value
from .identifier_filter import kw_filter as kwf

if TYPE_CHECKING:
    from systemrdl.node import AddressableNode
    from systemrdl.node import AddrmapNode, RegfileNode, RegNode, FieldNode, Node, MemNode, SignalNode


class RDLGenerator(DefinitionGenerator, RDLListener):

    def __init__(self) -> None:
        super().__init__()
        # Stack of deferred dynamic assignment lists, one entry per scope level.
        # Each entry is a list of (inst_name, prop_name, value) tuples to emit
        # as  inst->prop = value;  at the parent scope after the child closes.
        self._deferred_stack = [[]] # type: List[list]

    def get_content(self, node: 'Node') -> str:

        if node.type_name is not None:
            type_name = kwf(node.type_name)
        else:
            type_name = kwf(node.inst_name)

        self.start("addrmap", type_name)
        self.assign_properties(node)

        walker = RDLWalker(skip_not_present=False)
        walker.walk(node, self, skip_top=True)

        return self.finish()

    def assign_properties(self, node: 'Node') -> None:
        """
        - exclude 'reset' values that are integer
        - node-reference values (ref / ref[]) must be emitted as dynamic
          assignments at the parent scope, because the references resolve
          relative to siblings, not to the component body.
        """
        for prop_name in node.list_properties():
            value = node.get_property(prop_name)
            if prop_name == "reset" and isinstance(value, int):
                continue

            if self._is_node_ref_value(value):
                # Defer to parent scope: emit as  <inst>-><prop> = <value>;
                # after the current component's closing brace.
                # _deferred_stack[-2] is the parent ([-1] is this component).
                self._deferred_stack[-2].append((kwf(node.inst_name), prop_name, value))
                continue

            value_s = stringify_rdl_value(value)
            self.add_content(f"{prop_name} = {value_s};")

    @staticmethod
    def _is_node_ref_value(value: Any) -> bool:
        """Return True if value is a node ref or an array containing node refs."""
        if isinstance(value, (rdlnode.Node, rdltypes.PropertyReference)):
            return True
        if isinstance(value, list) and value and isinstance(value[0], (rdlnode.Node, rdltypes.PropertyReference)):
            return True
        return False

    def define_enum(self, enum: Type[rdltypes.UserEnum])-> None:
        self.push(f"enum {kwf(enum.type_name)}", "")
        for identifier, member in enum.members.items():
            if member.rdl_name or member.rdl_desc:
                self.add_content(f"{identifier} = {member.value} {{")
                if member.rdl_name:
                    self.add_content(f"    name = {stringify_rdl_value(member.rdl_name)};")
                if member.rdl_desc:
                    self.add_content(f"    desc = {stringify_rdl_value(member.rdl_desc)};")
                self.add_content("};")
            else:
                self.add_content(f"{identifier} = {member.value};")
        self.pop()


    def get_addressable_assignment(self, node: 'AddressableNode') -> str:
        a = f" @ 0x{node.raw_address_offset:X}"
        if node.is_array:
            a += f" += 0x{node.array_stride:X}"
        return a

    def enter_Addrmap(self, node: 'AddrmapNode') -> None:
        suffix = self.get_addressable_assignment(node)
        self.push("addrmap", kwf(node.inst_name), node.array_dimensions, suffix)
        self.assign_properties(node)

    def enter_Regfile(self, node: 'RegfileNode') -> None:
        suffix = self.get_addressable_assignment(node)
        self.push("regfile", kwf(node.inst_name), node.array_dimensions, suffix, node.external)
        self.assign_properties(node)

    def enter_Mem(self, node: 'MemNode') -> None:
        suffix = self.get_addressable_assignment(node)
        self.push("mem", kwf(node.inst_name), node.array_dimensions, suffix, True)
        self.assign_properties(node)

    def enter_Reg(self, node: 'RegNode') -> None:
        suffix = self.get_addressable_assignment(node)
        self.push("reg", kwf(node.inst_name), node.array_dimensions, suffix, node.external)
        self.assign_properties(node)

    def enter_Field(self, node: 'FieldNode') -> None:
        suffix = f"[{node.msb}:{node.lsb}]"
        reset = node.get_property('reset')
        if isinstance(reset, int):
            suffix += f" = 0x{reset:X}"

        self.push("field", kwf(node.inst_name), suffix=suffix)

        encode = node.get_property('encode')
        if encode is not None:
            self.define_enum(encode)

        self.assign_properties(node)

    def enter_Signal(self, node: 'SignalNode') -> None:
        self.push("signal", kwf(node.inst_name))
        self.assign_properties(node)

    def push(self, classname: str, inst_name: str, array_dimensions: "Optional[List[int]]" = None, suffix: "Optional[str]" = None, is_external: bool = False) -> None:
        self._deferred_stack.append([])
        super().push(classname, inst_name, array_dimensions, suffix, is_external)

    def pop(self) -> None:
        deferred = self._deferred_stack.pop()
        for inst_name, prop_name, value in deferred:
            value_s = stringify_rdl_value(value)
            self.add_content(f"{inst_name}->{prop_name} = {value_s};")
        super().pop()

    def finish(self) -> str:
        # Flush any deferred dynamic assignments collected at the top level
        # before calling finish (which bypasses pop()).
        for inst_name, prop_name, value in self._deferred_stack[0]:
            value_s = stringify_rdl_value(value)
            self.add_content(f"{inst_name}->{prop_name} = {value_s};")
        self._deferred_stack[0].clear()
        return super().finish()

    def exit_Component(self, node: 'Node') -> None:
        self.pop()

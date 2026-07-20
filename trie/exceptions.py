from typing import (
    Optional,
)

from eth_typing import (
    Hash32,
)
from hexbytes import (
    HexBytes,
)

from trie.constants import (
    NODE_TYPE_EXTENSION,
    NODE_TYPE_LEAF,
)
from trie.typing import (
    HexaryTrieNode,
    Nibbles,
    NibblesInput,
    NodeType,
)


class InvalidNibbles(Exception):
    pass


class InvalidNode(Exception):
    pass


class ValidationError(Exception):
    pass


class BadTrieProof(Exception):
    pass


class NodeOverrideError(Exception):
    pass


class InvalidKeyError(Exception):
    pass


class SyncRequestAlreadyProcessed(Exception):
    pass


class MissingTrieNode(Exception):

    def __init__(
        self,
        missing_node_hash: Hash32,
        root_hash: Hash32,
        requested_key: bytes,
        prefix: Nibbles = None,
        *args,
    ):
        if not isinstance(missing_node_hash, bytes):
            raise TypeError(
                "Missing node hash must be bytes, was: %r" % missing_node_hash
            )
        elif not isinstance(root_hash, bytes):
            raise TypeError("Root hash must be bytes, was: %r" % root_hash)
        elif not isinstance(requested_key, bytes):
            raise TypeError("Requested key must be bytes, was: %r" % requested_key)

        if prefix is not None:
            prefix_nibbles: Optional[Nibbles] = Nibbles(prefix)
        else:
            prefix_nibbles = None

        super().__init__(
            HexBytes(missing_node_hash),
            HexBytes(root_hash),
            HexBytes(requested_key),
            prefix_nibbles,
            *args,
        )

    def __repr__(self) -> str:
        return (
            f"MissingTrieNode({self.missing_node_hash!r}, {self.root_hash!r}, "
            f"{self.requested_key!r}, prefix={self.prefix!r})"
        )

    def __str__(self) -> str:
        return (
            f"Trie database is missing hash {self.missing_node_hash!r} needed to look "
            f"up node at prefix {self.prefix}, when searching for key "
            f"{self.requested_key!r} at root hash {self.root_hash!r}"
        )

    @property
    def missing_node_hash(self) -> HexBytes:
        pass

    @property
    def root_hash(self) -> HexBytes:
        pass

    @property
    def requested_key(self) -> HexBytes:
        pass

    @property
    def prefix(self) -> Optional[Nibbles]:
        pass


class MissingTraversalNode(Exception):

    def __init__(
        self, missing_node_hash: Hash32, nibbles_traversed: NibblesInput, *args
    ) -> None:
        if not isinstance(missing_node_hash, bytes):
            raise TypeError(
                "Missing node hash must be bytes, was: %r" % missing_node_hash
            )

        super().__init__(HexBytes(missing_node_hash), Nibbles(nibbles_traversed), *args)

    def __repr__(self) -> str:
        return (
            f"MissingTraversalNode({self.missing_node_hash!r}, "
            f"{self.nibbles_traversed!r})"
        )

    def __str__(self) -> str:
        return (
            f"Trie database is missing hash {self.missing_node_hash!r}, found when "
            f"traversing down {self.nibbles_traversed}."
        )

    @property
    def missing_node_hash(self) -> HexBytes:
        pass

    @property
    def nibbles_traversed(self) -> Nibbles:
        pass


class TraversedPartialPath(Exception):

    def __init__(
        self,
        nibbles_traversed: NibblesInput,
        node: HexaryTrieNode,
        untraversed_tail: NibblesInput,
        *args,
    ) -> None:
        super().__init__(
            Nibbles(nibbles_traversed),
            node,
            Nibbles(untraversed_tail),
            *args,
        )
        self._simulated_node = self._make_simulated_node()

    def __repr__(self) -> str:
        return (
            f"TraversedPartialPath({self.nibbles_traversed}, {self.node},"
            f" {self.untraversed_tail})"
        )

    def __str__(self) -> str:
        return (
            f"Could not traverse through {self.node} at {self.nibbles_traversed}, only "
            f"partially traversed with: {self.untraversed_tail}"
        )

    @property
    def nibbles_traversed(self) -> Nibbles:
        pass

    @property
    def node(self) -> HexaryTrieNode:
        pass

    @property
    def untraversed_tail(self) -> Nibbles:
        pass

    @property
    def simulated_node(self) -> HexaryTrieNode:
        pass

    def _make_simulated_node(self) -> HexaryTrieNode:
        pass


class PerfectVisibility(Exception):
    pass


class FullDirectionalVisibility(Exception):
    pass

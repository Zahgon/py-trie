import ast
from itertools import (
    zip_longest,
)
from typing import (
    Any,
    Dict,
    Iterable,
    Sequence,
    Tuple,
)

from eth_utils import (
    ValidationError,
    to_tuple,
)
from sortedcontainers import (
    SortedSet,
)

from trie.exceptions import (
    FullDirectionalVisibility,
    PerfectVisibility,
)
from trie.typing import (
    GenericSortedSet,
    HexaryTrieNode,
    Nibbles,
    NibblesInput,
)
from trie.utils.nibbles import (
    decode_nibbles,
    encode_nibbles,
)
from trie.utils.nodes import (
    key_starts_with,
)


class HexaryTrieFog:

    _unexplored_prefixes: GenericSortedSet[Nibbles]


    def __init__(self) -> None:
        self._unexplored_prefixes = SortedSet({()})

    def __repr__(self) -> str:
        return f"HexaryTrieFog<{self._unexplored_prefixes!r}>"

    @property
    def is_complete(self) -> bool:
        pass

    def explore(
        self, old_prefix_input: NibblesInput, foggy_sub_segments: Sequence[NibblesInput]
    ) -> "HexaryTrieFog":
        """
        The fog lifts from the old prefix. This call returns a HexaryTrieFog that
        narrows down the unexplored key prefixes. from the old prefix to the indicated
        children.

        For example, if only the key prefix 0x12 is unexplored, then calling
        explore((1, 2), ((3,), (0xe, 0xf))) would mark large swaths of 0x12 explored,
        leaving only two prefixes as unknown: 0x123 and 0x12ef. To continue exploring
        those prefixes, navigate to them using traverse() or traverse_from().

        The sub_segments_input may be empty, which means the old prefix has been fully
        explored.
        """
        old_prefix = Nibbles(old_prefix_input)
        sub_segments = [Nibbles(segment) for segment in foggy_sub_segments]
        new_fog_prefixes = self._unexplored_prefixes.copy()

        try:
            new_fog_prefixes.remove(old_prefix)
        except KeyError:
            raise ValidationError(
                f"Old parent {old_prefix} not found in {new_fog_prefixes!r}"
            )

        if len(set(sub_segments)) != len(sub_segments):
            raise ValidationError(
                f"Got duplicate sub_segments in {sub_segments} "
                f"to HexaryTrieFog.explore()"
            )

        all_lengths = {len(segment) for segment in sub_segments}
        if len(all_lengths) > 1:
            for segment in sub_segments:
                shorter_lengths = [
                    length for length in all_lengths if length < len(segment)
                ]
                for check_length in shorter_lengths:
                    trimmed_segment = segment[:check_length]
                    if trimmed_segment in sub_segments:
                        raise ValidationError(
                            f"Cannot add {segment} which is a child "
                            f"of segment {trimmed_segment}"
                        )

        new_fog_prefixes.update([old_prefix + segment for segment in sub_segments])
        return self._new_trie_fog(new_fog_prefixes)

    def mark_all_complete(
        self, prefix_inputs: Sequence[NibblesInput]
    ) -> "HexaryTrieFog":
        pass

    def nearest_unknown(self, key_input: NibblesInput = ()) -> Nibbles:
        pass

    def nearest_right(self, key_input: NibblesInput) -> Nibbles:
        """
        Find the foggy prefix that is nearest on the right to the supplied key.

        :raises PerfectVisibility: if there are no foggy prefixes to the right
        """
        key = Nibbles(key_input)

        index = self._unexplored_prefixes.bisect(key)

        if index == 0:
            try:
                return self._unexplored_prefixes[0]
            except IndexError as exc:
                raise PerfectVisibility(
                    "There are no more unexplored prefixes"
                ) from exc
        else:
            nearest_left = self._unexplored_prefixes[index - 1]

            if key_starts_with(key, nearest_left):
                return nearest_left
            else:
                try:
                    return self._unexplored_prefixes[index]
                except IndexError as exc:
                    raise FullDirectionalVisibility(
                        f"There are no unexplored prefixes to the right of {key}"
                    ) from exc

    @staticmethod
    @to_tuple
    def _prefix_distance(low_key: Nibbles, high_key: Nibbles) -> Iterable[int]:
        pass

    @classmethod
    def _new_trie_fog(cls, unexplored_prefixes: SortedSet) -> "HexaryTrieFog":
        """
        Convert a set of unexplored prefixes to a proper HexaryTrieFog object.
        """
        copy = cls()
        copy._unexplored_prefixes = unexplored_prefixes
        return copy

    def serialize(self) -> bytes:
        pass

    @classmethod
    def deserialize(cls, encoded: bytes) -> "HexaryTrieFog":
        pass

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, HexaryTrieFog):
            return False
        else:
            return self._unexplored_prefixes == other._unexplored_prefixes


class TrieFrontierCache:

    def __init__(self) -> None:
        self._cache: Dict[Nibbles, Tuple[HexaryTrieNode, Nibbles]] = {}

    def get(self, prefix: NibblesInput) -> Tuple[HexaryTrieNode, Nibbles]:
        """
        Find the cached node body of the parent of the given prefix.

        :return: parent node body, and the path from parent to the given prefix

        :raises KeyError: if there is no cached value for the prefix
        """
        return self._cache[Nibbles(prefix)]

    def add(
        self,
        node_prefix_input: NibblesInput,
        trie_node: HexaryTrieNode,
        sub_segments: Sequence[NibblesInput],
    ) -> None:
        """
        Add a new cached node body for each of the sub segments supplied. Later cache
        lookups will be in the form of get(node_prefix + sub_segments[0]).

        :param node_prefix: the path from the root to the cached node
        :param trie_node: the body to cache
        :param sub_segments: all of the children of the parent which should be made
            indexable
        """
        node_prefix = Nibbles(node_prefix_input)

        if node_prefix != ():
            self._cache.pop(Nibbles(node_prefix), None)

        for segment in sub_segments:
            new_prefix = node_prefix + Nibbles(segment)
            self._cache[new_prefix] = (trie_node, Nibbles(segment))

    def delete(self, prefix: NibblesInput) -> None:
        """
        Delete the cache of the parent node for the given prefix. This only deletes
        this prefix's reference to the parent node, not all references to the parent
        node.
        """
        self._cache.pop(Nibbles(prefix), None)

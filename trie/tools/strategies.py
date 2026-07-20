from hypothesis import (
    strategies as st,
)

from trie import (
    HexaryTrie,
)


@st.composite
def random_trie_strategy(draw):
    trie_items = draw(
        st.lists(
            st.tuples(
                st.binary(max_size=32),
                st.binary(min_size=1, max_size=64),
            ),
            unique=True,
            max_size=512,
        )
    )

    trie = HexaryTrie({})
    for key, value in trie_items:
        trie[key] = value
    return trie, dict(trie_items)


@st.composite
def trie_keys_with_extensions(draw, allow_empty_trie=True):
    """
    Build trie keys that tend to have lots of extension/branch/leaf nodes.
    Anecdotally, this was more likely to produce examples like the one
    in test_trie_walk_root_change_with_traverse() about TraversedPartialPath.
    """
    if allow_empty_trie and draw(st.integers(min_value=0, max_value=200)) == 0:
        return ()

    def build_up_from_children(children):
        pass

    tree = draw(
        st.recursive(
            st.tuples(
                st.binary(min_size=0, max_size=3),
            ),
            build_up_from_children,
        )
    )

    def unroll_keys(node):
        if len(node) == 1:
            yield node[0]
        elif len(node) == 4:
            for subkey in unroll_keys(node[1]):
                yield node[0] + subkey
            for subkey in unroll_keys(node[3]):
                yield node[2] + subkey

    return tuple(set(unroll_keys(tree)))


def trie_from_keys(keys, min_value_length=1):
    trie = HexaryTrie({})
    contents = {}
    with trie.squash_changes() as batch:
        for key in keys:
            value = (b"v" + key).ljust(min_value_length, b"3")
            batch[key] = value
            contents[key] = value

    return trie, contents

from eth_hash.auto import (
    keccak,
)

from trie.constants import (
    BLANK_HASH,
    BRANCH_TYPE,
    BYTE_0,
    BYTE_1,
    KV_TYPE,
    LEAF_TYPE,
)
from trie.exceptions import (
    NodeOverrideError,
)
from trie.utils.binaries import (
    encode_to_bin,
)
from trie.utils.nodes import (
    encode_branch_node,
    encode_kv_node,
    encode_leaf_node,
    get_common_prefix_length,
    parse_node,
)
from trie.validation import (
    validate_is_bin_node,
    validate_is_bytes,
)


class BinaryTrie:
    def __init__(self, db, root_hash=BLANK_HASH):
        self.db = db
        validate_is_bytes(root_hash)
        self.root_hash = root_hash

    def get(self, key):
        """
        Fetches the value with a given keypath from the given node.

        Key will be encoded into binary array format first.
        """
        validate_is_bytes(key)

        return self._get(self.root_hash, encode_to_bin(key))

    def _get(self, node_hash, keypath):
        """
        Note: keypath should be in binary array format, i.e., encoded by encode_to_bin()
        """
        if node_hash == BLANK_HASH:
            return None
        nodetype, left_child, right_child = parse_node(self.db[node_hash])
        if nodetype == LEAF_TYPE:
            if keypath:
                return None
            return right_child
        elif nodetype == KV_TYPE:
            if not keypath:
                return None
            if keypath[: len(left_child)] == left_child:
                return self._get(right_child, keypath[len(left_child) :])
            else:
                return None
        elif nodetype == BRANCH_TYPE:
            if not keypath:
                return None
            if keypath[:1] == BYTE_0:
                return self._get(left_child, keypath[1:])
            else:
                return self._get(right_child, keypath[1:])

    def set(self, key, value):
        pass

    def _set(self, node_hash, keypath, value, if_delete_subtrie=False):
        """
        If if_delete_subtrie is set to True, what it will do is that it take in a
        keypath and traverse til the end of keypath, then delete the whole subtrie
        of that node.

        Note: keypath should be in binary array format, i.e., encoded by encode_to_bin()
        """
        if node_hash == BLANK_HASH:
            if value:
                return self._hash_and_save(
                    encode_kv_node(
                        keypath, self._hash_and_save(encode_leaf_node(value))
                    )
                )
            else:
                return BLANK_HASH
        nodetype, left_child, right_child = parse_node(self.db[node_hash])
        if nodetype == LEAF_TYPE:
            if keypath:
                raise NodeOverrideError(
                    "Fail to set the value because the prefix of it's key"
                    " is the same as existing key"
                )
            if if_delete_subtrie:
                return BLANK_HASH
            return self._hash_and_save(encode_leaf_node(value)) if value else BLANK_HASH
        elif nodetype == KV_TYPE:
            if not keypath:
                if if_delete_subtrie:
                    return BLANK_HASH
                else:
                    raise NodeOverrideError(
                        "Fail to set the value because it's key"
                        " is the prefix of other existing key"
                    )
            return self._set_kv_node(
                keypath,
                node_hash,
                nodetype,
                left_child,
                right_child,
                value,
                if_delete_subtrie,
            )
        elif nodetype == BRANCH_TYPE:
            if not keypath:
                if if_delete_subtrie:
                    return BLANK_HASH
                else:
                    raise NodeOverrideError(
                        "Fail to set the value because it's key"
                        " is the prefix of other existing key"
                    )
            return self._set_branch_node(
                keypath, nodetype, left_child, right_child, value, if_delete_subtrie
            )
        raise Exception("Invariant: This shouldn't ever happen")

    def _set_kv_node(
        self,
        keypath,
        node_hash,
        node_type,
        left_child,
        right_child,
        value,
        if_delete_subtrie=False,
    ):
        if if_delete_subtrie:
            if len(keypath) < len(left_child) and keypath == left_child[: len(keypath)]:
                return BLANK_HASH
        if keypath[: len(left_child)] == left_child:
            subnode_hash = self._set(
                right_child,
                keypath[len(left_child) :],
                value,
                if_delete_subtrie,
            )
            if subnode_hash == BLANK_HASH:
                return BLANK_HASH
            subnodetype, sub_left_child, sub_right_child = parse_node(
                self.db[subnode_hash]
            )
            if subnodetype == KV_TYPE:
                return self._hash_and_save(
                    encode_kv_node(left_child + sub_left_child, sub_right_child)
                )
            else:
                return self._hash_and_save(encode_kv_node(left_child, subnode_hash))
        else:
            common_prefix_len = get_common_prefix_length(
                left_child, keypath[: len(left_child)]
            )
            if not value or if_delete_subtrie:
                return node_hash
            if len(keypath) == common_prefix_len + 1:
                valnode = self._hash_and_save(encode_leaf_node(value))
            else:
                if len(keypath) <= common_prefix_len:
                    raise NodeOverrideError(
                        "Fail to set the value because it's key"
                        " is the prefix of other existing key"
                    )
                valnode = self._hash_and_save(
                    encode_kv_node(
                        keypath[common_prefix_len + 1 :],
                        self._hash_and_save(encode_leaf_node(value)),
                    )
                )
            if len(left_child) == common_prefix_len + 1:
                oldnode = right_child
            else:
                oldnode = self._hash_and_save(
                    encode_kv_node(left_child[common_prefix_len + 1 :], right_child)
                )
            if keypath[common_prefix_len : common_prefix_len + 1] == BYTE_1:
                newsub = self._hash_and_save(encode_branch_node(oldnode, valnode))
            else:
                newsub = self._hash_and_save(encode_branch_node(valnode, oldnode))
            if common_prefix_len:
                return self._hash_and_save(
                    encode_kv_node(left_child[:common_prefix_len], newsub)
                )
            else:
                return newsub

    def _set_branch_node(
        self,
        keypath,
        node_type,
        left_child,
        right_child,
        value,
        if_delete_subtrie=False,
    ):
        if keypath[:1] == BYTE_0:
            new_left_child = self._set(
                left_child, keypath[1:], value, if_delete_subtrie
            )
            new_right_child = right_child
        else:
            new_right_child = self._set(
                right_child, keypath[1:], value, if_delete_subtrie
            )
            new_left_child = left_child
        if new_left_child == BLANK_HASH or new_right_child == BLANK_HASH:
            subnodetype, sub_left_child, sub_right_child = parse_node(
                self.db[
                    new_left_child if new_left_child != BLANK_HASH else new_right_child
                ]
            )
            first_bit = BYTE_1 if new_right_child != BLANK_HASH else BYTE_0
            if subnodetype == KV_TYPE:
                return self._hash_and_save(
                    encode_kv_node(first_bit + sub_left_child, sub_right_child)
                )
            elif subnodetype in (BRANCH_TYPE, LEAF_TYPE):
                return self._hash_and_save(
                    encode_kv_node(
                        first_bit,
                        new_left_child
                        if new_left_child != BLANK_HASH
                        else new_right_child,
                    )
                )
        else:
            return self._hash_and_save(
                encode_branch_node(new_left_child, new_right_child)
            )

    def exists(self, key):
        pass

    def delete(self, key):
        """
        Equals to setting the value to None
        """
        validate_is_bytes(key)

        self.root_hash = self._set(self.root_hash, encode_to_bin(key), b"")

    def delete_subtrie(self, key):
        pass

    @property
    def root_node(self):
        pass

    @root_node.setter
    def root_node(self, node):
        pass

    def _hash_and_save(self, node):
        """
        Saves a node into the database and returns its hash
        """
        validate_is_bin_node(node)

        node_hash = keccak(node)
        self.db[node_hash] = node
        return node_hash

    def __getitem__(self, key):
        return self.get(key)

    def __setitem__(self, key, value):
        return self.set(key, value)

    def __delitem__(self, key):
        return self.delete(key)

    def __contains__(self, key):
        return self.exists(key)

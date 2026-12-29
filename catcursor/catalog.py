"""Stable pet IDs: the first four keep the 1.0.1 preference mapping."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Coat:
    title: str
    fur: str
    stripe: str
    shade: str
    light: str
    patch: str
    kind: str = "cat"
    pattern: str = "solid"
    eyes: str = "8cba86"


COATS = (
    Coat("橘白", "edb36a", "b87537", "b87f4e", "ffe5b8", "fff1db", pattern="tabby"),
    Coat("奶牛", "494855", "292b38", "30303e", "797888", "fff5e8", pattern="bicolor"),
    Coat("蓝灰", "9aaecb", "687c9c", "697f9f", "d6e3f3", "ccd7e6", pattern="tabby"),
    Coat("三花", "fff1df", "d38c4b", "cbb8a9", "fffaf1", "58515c", pattern="calico"),
    Coat("美短银虎斑", "c5c8cf", "656b7c", "8e94a4", "f1f0f5", "f6ece2", pattern="tabby"),
    Coat("英短蓝白", "91a4c1", "647899", "697d9e", "cbd9ec", "fff5e7", pattern="bicolor"),
    Coat("金渐层", "e8c28a", "b48b51", "bc945e", "fff0ce", "fff1db", pattern="shaded"),
    Coat("银渐层", "e2e4e7", "8a97a9", "a3adbb", "ffffff", "fff8f1", pattern="shaded"),
    Coat("布偶", "eadfd8", "806f71", "b3a7a4", "fff8f2", "8a757a", "fluffy", "point", "73b8ed"),
    Coat("暹罗", "dfc6a5", "736063", "b09984", "f8ead3", "756064", pattern="point", eyes="72b5ee"),
    Coat("白波斯", "f2e8e8", "cbbdc5", "c6b9c7", "ffffff", "fff6f2", "fluffy", eyes="b0bc85"),
    Coat("黑猫", "474653", "282937", "272936", "797386", "827b8b", eyes="e8c16b"),
    Coat("奶油卷耳", "edcba1", "c28f67", "c39b7f", "fff0d9", "fff1e0", "fold", "tabby"),
    Coat("狸花", "ac977e", "605345", "7d6a5e", "decab0", "eee0c9", pattern="tabby"),
    Coat("玳瑁", "635356", "d2a16f", "423b46", "b79484", "c58d58", pattern="tortie"),
    Coat("缅因", "b9a493", "6f605b", "82736c", "e4d5c3", "f0e4d4", "fluffy", "tabby"),
    Coat("德文卷毛", "c9ae9d", "9b7d72", "a28a81", "f0d9c7", "ffe9d6", "devon", "shaded"),
    Coat("异瞳白猫", "f0e8e6", "c6bcc9", "c5bccb", "ffffff", "fff4e9", eyes="odd"),
    Coat("哈士奇", "8a96aa", "4f5d76", "5a6a83", "cbd4e2", "fff5ec", "husky", "bicolor", "7ebde9"),
    Coat("柯基", "dfa369", "b37d4e", "b97d50", "ffe0ad", "fff2df", "corgi", "bicolor", "876a56"),
    Coat("柴犬", "d6a26d", "a67145", "ac784e", "ffe0ad", "fff0d8", "shiba", "bicolor", "82644c"),
    Coat("萨摩耶", "efe6de", "cbbeb7", "c8bdbb", "ffffff", "fffaf0", "samoyed", eyes="8c7566"),
    Coat("金毛", "e1bc80", "ba8e52", "b7905f", "ffebc1", "f7dfb7", "retriever", eyes="8b6b4b"),
    Coat("边境牧羊犬", "555563", "30323f", "343745", "9692a1", "fff6eb", "collie", "bicolor", "a79572"),
)

PET_COUNT = len(COATS)
DOG_KINDS = frozenset(("husky", "corgi", "shiba", "samoyed", "retriever", "collie"))

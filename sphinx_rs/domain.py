#
# Copyright 2026 djungelorm
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#

""" The rust domain: directives for the items of a Rust module, and roles that refer to them

A module directive sets the module of the items after it. A struct, enum, trait or type alias is named
within the module, and a function, field, variant or constant within the type whose directive holds it. A
role refers to an item by its path within the current type or module, from the crate's root, or in full,
such as ``shapes::Polygon::new``.

The paths in a signature link to the items they name, and stay plain text when the item is not documented,
as for ``Result`` or ``Option``.
"""

import re
from collections.abc import Iterator, Set
from typing import Any, ClassVar, cast

from docutils import nodes
from docutils.nodes import Element, Node
from sphinx import addnodes
from sphinx.addnodes import desc_signature, pending_xref
from sphinx.application import Sphinx
from sphinx.builders import Builder
from sphinx.directives import ObjectDescription
from sphinx.domains import Domain, ObjType
from sphinx.environment import BuildEnvironment
from sphinx.locale import _
from sphinx.roles import XRefRole
from sphinx.util.docfields import Field, GroupedField
from sphinx.util.docutils import SphinxDirective
from sphinx.util.nodes import make_refnode

# The name at the start of a signature, after an optional async, which may be a path within the module
_NAME = re.compile(r'\s*(async\s+)?([A-Za-z_]\w*(?:::[A-Za-z_]\w*)*)(.*)', re.DOTALL)

# A path in a signature
_PATH = re.compile(r'[A-Za-z_]\w*(?:::[A-Za-z_]\w*)*')

# The reference type of a path in a signature, which falls back to plain text
_SIGNATURE_PATH = 'sigpath'

# The names in a signature that stay plain text, as a documented type of the same name would take their links
_PRELUDE = {'Option', 'Result', 'Self', 'String', 'Vec', 'HashMap', 'HashSet'}


def _signature_text(text: str, env: BuildEnvironment) -> list[Node]:
    """ The nodes of the part of a signature after its name, with a reference for each path that names a type """
    result: list[Node] = []
    position = 0
    for match in _PATH.finditer(text):
        path = match.group(0)
        # Text always separates two paths, and the name from the first
        result.append(nodes.Text(text[position:match.start()]))
        position = match.end()
        # A type's name starts with a capital, and a path to one holds a ::
        if path not in _PRELUDE and (path[0].isupper() or '::' in path):
            ref = pending_xref('', nodes.inline(path, path), refdomain='rust', reftype=_SIGNATURE_PATH,
                               reftarget=path)
            ref['rust:module'] = env.ref_context.get('rust:module')
            ref['rust:type'] = env.ref_context.get('rust:type')
            result.append(ref)
        else:
            result.append(nodes.Text(path))
    if position < len(text):
        result.append(nodes.Text(text[position:]))
    return result


class RustItem(ObjectDescription[str]):
    """ An item of a module, documented with its signature: the name, then the rest as Rust declares it """

    doc_field_types = [
        GroupedField('parameter', label=_('Parameters'), names=('param', 'parameter'), can_collapse=True),
        Field('returnvalue', label=_('Returns'), has_arg=False, names=('returns', 'return')),
    ]

    # The words shown before the name, such as pub fn
    keyword = ''
    # Whether the item is named within the type that holds it
    member = False
    # Whether the items the directive holds are named within it
    container = False

    def handle_signature(self, sig: str, signode: desc_signature) -> str:
        match = _NAME.match(sig)
        if match is None:
            raise ValueError(f'No name in the Rust signature {sig!r}')
        is_async, name, rest = match.groups()
        keyword = self.keyword
        # The items of a trait are public as the trait is, and take no pub
        if self.member and self.env.ref_context.get('rust:kind') == 'trait':
            keyword = keyword.removeprefix('pub').strip()
        if is_async and keyword.endswith('fn'):
            keyword = keyword.removesuffix('fn') + 'async fn'
        if keyword:
            signode += addnodes.desc_annotation(keyword + ' ', keyword + ' ')
        signode += addnodes.desc_name(name, name)
        rest = rest.rstrip()
        if rest:
            signode += _signature_text(rest, self.env)
        owner = self.env.ref_context.get('rust:type') if self.member else None
        return '::'.join(part for part in (owner or self.env.ref_context.get('rust:module'), name) if part)

    def add_target_and_index(self, name: str, sig: str, signode: desc_signature) -> None:
        target = 'rust-' + name.replace('::', '.')
        if target not in self.state.document.ids:
            signode['names'].append(target)
            signode['ids'].append(target)
            self.state.document.note_explicit_target(signode)
            cast('RustDomain', self.env.get_domain('rust')).note_object(name, self.objtype, target)
        if 'no-index-entry' not in self.options:
            self.indexnode['entries'].append(('single', name, target, '', None))

    def before_content(self) -> None:
        if self.container and self.names:
            self.env.ref_context['rust:type'] = self.names[-1]
            self.env.ref_context['rust:kind'] = self.objtype

    def after_content(self) -> None:
        if self.container:
            self.env.ref_context.pop('rust:type', None)
            self.env.ref_context.pop('rust:kind', None)


class RustStruct(RustItem):
    keyword = 'pub struct'
    container = True


class RustEnum(RustItem):
    keyword = 'pub enum'
    container = True


class RustTrait(RustItem):
    keyword = 'pub trait'
    container = True


class RustTypeAlias(RustItem):
    keyword = 'pub type'


class RustFunction(RustItem):
    keyword = 'pub fn'
    member = True


class RustConstant(RustItem):
    keyword = 'pub const'
    member = True


class RustField(RustItem):
    keyword = 'pub'
    member = True


class RustVariant(RustItem):
    member = True


class RustModule(SphinxDirective):
    """ Sets the module of the items that follow """

    has_content = False
    required_arguments = 1

    def run(self) -> list[Node]:
        name = self.arguments[0].strip()
        self.env.ref_context['rust:module'] = name
        target = 'rust-module-' + name.replace('::', '.')
        node = nodes.target('', '', ids=[target], ismod=True)
        self.state.document.note_explicit_target(node)
        cast('RustDomain', self.env.get_domain('rust')).note_object(name, 'module', target)
        return [node]


class RustXRefRole(XRefRole):
    def process_link(self, env: BuildEnvironment, refnode: Element, has_explicit_title: bool,
                     title: str, target: str) -> tuple[str, str]:
        refnode['rust:module'] = env.ref_context.get('rust:module')
        refnode['rust:type'] = env.ref_context.get('rust:type')
        # A leading ~ shows only the last part of the path
        if not has_explicit_title and title.startswith('~'):
            title = title[1:].rsplit('::', 1)[-1]
        return title, target.lstrip('~')


class RustDomain(Domain):
    name = 'rust'
    label = 'Rust'
    object_types = {
        'module': ObjType(_('module'), 'mod'),
        'struct': ObjType(_('struct'), 'struct', 'type'),
        'enum': ObjType(_('enum'), 'enum', 'type'),
        'trait': ObjType(_('trait'), 'trait', 'type'),
        'typealias': ObjType(_('type alias'), 'type'),
        'fn': ObjType(_('function'), 'fn'),
        'const': ObjType(_('constant'), 'const'),
        'field': ObjType(_('field'), 'field'),
        'variant': ObjType(_('variant'), 'variant'),
    }
    directives = {
        'module': RustModule,
        'struct': RustStruct,
        'enum': RustEnum,
        'trait': RustTrait,
        'type': RustTypeAlias,
        'fn': RustFunction,
        'const': RustConstant,
        'field': RustField,
        'variant': RustVariant,
    }
    roles = {role: RustXRefRole()
             for role in ('mod', 'struct', 'enum', 'trait', 'type', 'fn', 'const', 'field', 'variant')}
    initial_data: ClassVar[dict[str, Any]] = {'objects': {}}

    @property
    def objects(self) -> dict[str, tuple[str, str, str]]:
        """ Map the full path of each item to its page, object type and node id """
        return cast(dict[str, tuple[str, str, str]], self.data.setdefault('objects', {}))

    def note_object(self, name: str, objtype: str, target: str) -> None:
        self.objects[name] = (self.env.docname, objtype, target)

    def clear_doc(self, docname: str) -> None:
        for name, (doc, _objtype, _target) in list(self.objects.items()):
            if doc == docname:
                del self.objects[name]

    def merge_domaindata(self, docnames: Set[str], otherdata: dict[str, Any]) -> None:
        for name, entry in otherdata['objects'].items():
            if entry[0] in docnames:
                self.objects[name] = entry

    def _find(self, node: pending_xref, target: str) -> str | None:
        """ The full path of the item a reference names: in the current type, in the current module, from the
        crate's root, or in full """
        module = node.get('rust:module')
        owner = node.get('rust:type')
        candidates = []
        if owner:
            candidates.append(f'{owner}::{target}')
        if module:
            candidates.append(f'{module}::{target}')
            candidates.append(f'{module.split("::")[0]}::{target}')
        candidates.append(target)
        return next((name for name in candidates if name in self.objects), None)

    def resolve_xref(self, env: BuildEnvironment, fromdocname: str, builder: Builder, typ: str, target: str,
                     node: pending_xref, contnode: Element) -> nodes.reference | None:
        name = self._find(node, target)
        if name is None:
            return None
        docname, _objtype, anchor = self.objects[name]
        return make_refnode(builder, fromdocname, docname, anchor, contnode, name)

    def resolve_any_xref(self, env: BuildEnvironment, fromdocname: str, builder: Builder, target: str,
                         node: pending_xref, contnode: Element) -> list[tuple[str, nodes.reference]]:
        name = self._find(node, target)
        if name is None:
            return []
        docname, objtype, anchor = self.objects[name]
        role = 'rust:' + self.object_types[objtype].roles[0]
        return [(role, make_refnode(builder, fromdocname, docname, anchor, contnode, name))]

    def get_objects(self) -> Iterator[tuple[str, str, str, str, str, int]]:
        for name, (docname, objtype, anchor) in self.objects.items():
            yield name, name, objtype, docname, anchor, 1


def plain_signature_path(app: Sphinx, env: BuildEnvironment, node: pending_xref, contnode: Element) -> Element | None:
    """ A path in a signature that names no documented item, which stays as its text """
    if node.get('refdomain') == 'rust' and node.get('reftype') == _SIGNATURE_PATH:
        return contnode
    return None

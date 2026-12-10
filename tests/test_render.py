import pytest
from conftest import references, resolved_doctree, signatures, warnings
from docutils import nodes
from sphinx import addnodes

SOURCE = '''
.. rust:module:: shapes

.. rust:struct:: Polygon

   .. rust:field:: vertices: Vec<Point>

   .. rust:fn:: new(vertices: Vec<Point>) -> Result<Polygon>
                async new_async(vertices: Vec<Point>) -> Result<Polygon>

   .. rust:const:: MAX_SIDES: usize = 100

   References from the type: :rust:fn:`new`, :rust:field:`vertices`.

.. rust:struct:: Point

.. rust:trait:: Shape

   .. rust:fn:: area(&self) -> f64

.. rust:enum:: Error

   .. rust:variant:: TooManySides(usize)

.. rust:type:: Result<T> = std::result::Result<T, Error>

.. rust:fn:: unit_square() -> Polygon

References: :rust:struct:`Polygon`, :rust:fn:`Polygon::new`, :rust:fn:`~shapes::Polygon::new_async`,
:rust:const:`Polygon::MAX_SIDES`, :rust:trait:`the trait <Shape>`, :rust:fn:`Shape::area`, :rust:enum:`Error`,
:rust:variant:`Error::TooManySides`, :rust:type:`Result`, :rust:fn:`unit_square`, :rust:mod:`shapes`.
'''


@pytest.fixture
def app(build):
    return build(SOURCE)


def test_no_warnings(app):
    assert warnings(app) == []


@pytest.mark.parametrize('node_id, text', [
    ('rust-shapes.Polygon', 'pub struct Polygon'),
    ('rust-shapes.Polygon.vertices', 'pub vertices: Vec<Point>'),
    ('rust-shapes.Polygon.new', 'pub fn new(vertices: Vec<Point>) -> Result<Polygon>'),
    ('rust-shapes.Polygon.new_async', 'pub async fn new_async(vertices: Vec<Point>) -> Result<Polygon>'),
    ('rust-shapes.Polygon.MAX_SIDES', 'pub const MAX_SIDES: usize = 100'),
    ('rust-shapes.Shape', 'pub trait Shape'),
    ('rust-shapes.Shape.area', 'fn area(&self) -> f64'),
    ('rust-shapes.Error', 'pub enum Error'),
    ('rust-shapes.Error.TooManySides', 'TooManySides(usize)'),
    ('rust-shapes.Result', 'pub type Result<T> = std::result::Result<T, Error>'),
    ('rust-shapes.unit_square', 'pub fn unit_square() -> Polygon'),
])
def test_signature(app, node_id, text):
    assert signatures(app)[node_id] == text


def test_references(app):
    assert references(app) == {
        'new': 'rust-shapes.Polygon.new',
        'vertices': 'rust-shapes.Polygon.vertices',
        'Polygon': 'rust-shapes.Polygon',
        'Polygon::new': 'rust-shapes.Polygon.new',
        'new_async': 'rust-shapes.Polygon.new_async',
        'Polygon::MAX_SIDES': 'rust-shapes.Polygon.MAX_SIDES',
        'the trait': 'rust-shapes.Shape',
        'Shape::area': 'rust-shapes.Shape.area',
        'Error': 'rust-shapes.Error',
        'Error::TooManySides': 'rust-shapes.Error.TooManySides',
        'Result': 'rust-shapes.Result',
        'unit_square': 'rust-shapes.unit_square',
        'shapes': 'rust-module-shapes',
        'Point': 'rust-shapes.Point',
    }


def signature_links(app, node_id):
    """ The linked names in a signature, and their targets """
    signature = next(node for node in resolved_doctree(app).findall(addnodes.desc_signature) if node_id in node['ids'])
    return [(ref.astext(), ref['refid']) for ref in signature.findall(nodes.reference)]


@pytest.mark.parametrize('node_id, links', [
    ('rust-shapes.Polygon.vertices', [('Point', 'rust-shapes.Point')]),
    ('rust-shapes.Polygon.new', [('Point', 'rust-shapes.Point'), ('Polygon', 'rust-shapes.Polygon')]),
    ('rust-shapes.Result', [('Error', 'rust-shapes.Error')]),
    ('rust-shapes.unit_square', [('Polygon', 'rust-shapes.Polygon')]),
    ('rust-shapes.Shape.area', []),
])
def test_signature_links(app, node_id, links):
    assert signature_links(app, node_id) == links


def test_signature_path_in_other_module(build):
    app = build('.. rust:module:: shapes\n\n.. rust:struct:: Point\n\n.. rust:module:: shapes::draw\n\n'
                '.. rust:fn:: plot(a: Point, b: shapes::Point, c: draw::Pen, d: T)\n\n'
                '.. rust:struct:: Pen\n')
    assert warnings(app) == []
    assert signature_links(app, 'rust-shapes.draw.plot') == [
        ('Point', 'rust-shapes.Point'), ('shapes::Point', 'rust-shapes.Point'), ('draw::Pen', 'rust-shapes.draw.Pen')]


def test_signature_undocumented_paths(build):
    app = build('.. rust:fn:: run(a: Arc<dyn std::error::Error>, b: &\'static str) -> Self\n')
    assert warnings(app) == []
    assert signatures(app)['rust-run'] == "pub fn run(a: Arc<dyn std::error::Error>, b: &'static str) -> Self"
    assert signature_links(app, 'rust-run') == []


def test_index_entries(app):
    entries = [entry[1] for node in resolved_doctree(app).findall(addnodes.index) for entry in node['entries']]
    assert entries == ['shapes::Polygon', 'shapes::Polygon::vertices', 'shapes::Polygon::new',
                       'shapes::Polygon::new_async', 'shapes::Polygon::MAX_SIDES', 'shapes::Point', 'shapes::Shape',
                       'shapes::Shape::area', 'shapes::Error', 'shapes::Error::TooManySides', 'shapes::Result',
                       'shapes::unit_square']


def test_no_index_entry(build):
    app = build('.. rust:fn:: run()\n   :no-index-entry:\n\n:rust:fn:`run`\n')
    assert [node['entries'] for node in resolved_doctree(app).findall(addnodes.index)] == [[]]
    assert references(app) == {'run': 'rust-run'}


def test_no_index_type(build):
    app = build('.. rust:module:: shapes\n\n.. rust:struct:: geometry::Polygon\n   :no-index:\n\n'
                '   .. rust:fn:: area(&self) -> f64\n\n:rust:fn:`geometry::Polygon::area`\n')
    assert warnings(app) == []
    assert references(app) == {'geometry::Polygon::area': 'rust-shapes.geometry.Polygon.area'}


def test_no_module(build):
    app = build('.. rust:struct:: Point\n\n   .. rust:fn:: new()\n\n:rust:fn:`Point::new`\n')
    assert warnings(app) == []
    assert references(app) == {'Point::new': 'rust-Point.new'}


def test_reference_from_crate_root(build):
    app = build('.. rust:module:: shapes\n\n.. rust:struct:: Point\n\n.. rust:module:: shapes::draw\n\n'
                ':rust:struct:`Point`\n')
    assert warnings(app) == []
    assert references(app) == {'Point': 'rust-shapes.Point'}


def test_module_on_other_page(build):
    app = build(':rust:struct:`shapes::Polygon` :rust:mod:`shapes`', pages={
        'other': ':orphan:\n\n.. rust:module:: shapes\n\n.. rust:struct:: Polygon\n',
    })
    assert warnings(app) == []
    assert references(app) == {'shapes::Polygon': 'other.html#rust-shapes.Polygon',
                               'shapes': 'other.html#rust-module-shapes'}


def test_missing_reference(build):
    app = build(':rust:struct:`Missing`')
    assert warnings(app) == [f'{app.srcdir / "index.rst"}:1: WARNING: rust:struct reference target not found: Missing']
    assert references(app) == {}


def test_any_reference(build):
    app = build('.. rust:module:: shapes\n\n.. rust:struct:: Polygon\n\n'
                '.. _label:\n\nLabel\n-----\n\n:any:`Polygon` :any:`label`\n')
    assert warnings(app) == []
    assert references(app) == {'Polygon': 'rust-shapes.Polygon', 'Label': 'label'}


def test_no_name(build):
    app = build('.. rust:struct:: &Point\n\n   .. rust:field:: x: f64\n')
    assert warnings(app) == []
    assert signatures(app) == {'rust-x': 'pub x: f64'}
    assert app.env.get_domain('rust').objects == {'x': ('index', 'field', 'rust-x')}


def test_duplicate(build):
    app = build('.. rust:fn:: run()\n\n.. rust:fn:: run()\n')
    assert warnings(app) == []
    assert [node['ids'] for node in resolved_doctree(app).findall(addnodes.desc_signature)] == [['rust-run'], []]


def test_rebuild_removes_items(build, tmp_path):
    app = build('.. rust:fn:: run()\n', pages={'other': ':orphan:\n\n.. rust:fn:: stop()\n'})
    (tmp_path / 'index.rst').write_text('.. rust:fn:: start()\n')
    app.build()
    assert app.env.get_domain('rust').objects == {'start': ('index', 'fn', 'rust-start'),
                                                  'stop': ('other', 'fn', 'rust-stop')}


def test_parallel_build(build):
    pages = {f'page{i}': f':orphan:\n\n.. rust:module:: shapes\n\n.. rust:struct:: T{i}\n' for i in range(8)}
    app = build(':rust:struct:`shapes::T0` :rust:struct:`shapes::T3`', pages=pages, parallel=2)
    assert warnings(app) == []
    assert references(app) == {'shapes::T0': 'page0.html#rust-shapes.T0',
                               'shapes::T3': 'page3.html#rust-shapes.T3'}


def test_objects_inventory(app):
    assert ('shapes::Polygon::new', 'shapes::Polygon::new', 'fn', 'index', 'rust-shapes.Polygon.new',
            1) in list(app.env.get_domain('rust').get_objects())

# sphinx-rs

A Sphinx domain for documenting Rust APIs.

## Usage

Install using pip:

```
pip install sphinx-rs
```

Enable the extension in your `conf.py`:

```py
extensions = ['sphinx_rs']
```

Document a module and its items with the `rust` directives:

```rst
.. rust:module:: shapes

.. rust:struct:: Polygon

   A shape with straight sides.

   .. rust:field:: vertices: Vec<Point>

      The vertices, in order.

   .. rust:fn:: new(vertices: Vec<Point>) -> Result<Polygon>
                async new_async(vertices: Vec<Point>) -> Result<Polygon>

      :param vertices: The vertices, in order.
      :return: The polygon.

   .. rust:const:: MAX_SIDES: usize = 100

.. rust:enum:: Error

   .. rust:variant:: TooManySides(usize)

.. rust:trait:: Shape

   .. rust:fn:: area(&self) -> f64

.. rust:type:: Result<T> = std::result::Result<T, Error>
```

See [`tests/roots/test-basic/index.rst`](https://github.com/djungelorm/sphinx-rs/blob/main/tests/roots/test-basic/index.rst) for more examples.

## Directives

- `rust:module`: sets the module of the directives and references that follow, and is the target of references to the module.
- `rust:struct`, `rust:enum`, `rust:trait` and `rust:type`: an item of the module. The name may be a path within the module, such as `geometry::Polygon`.
- `rust:fn`, `rust:const`, `rust:field` and `rust:variant`: an item of the type whose directive holds it, or of the module outside one.

Each signature starts with the item's name, after an optional `async`. The rest of the signature is shown as written. The items of a trait take no `pub`. Document parameters with `param` and the result with `return`.

The paths in a signature that name a type link to the type, such as `Point` or `shapes::Point`. A path to an undocumented type is plain text, and so are `Option`, `Result`, `Self`, `String`, `Vec`, `HashMap` and `HashSet`.

## Roles

Reference an item with `rust:mod`, `rust:struct`, `rust:enum`, `rust:trait`, `rust:type`, `rust:fn`, `rust:const`, `rust:field` or `rust:variant`:

```rst
:rust:struct:`Polygon`, :rust:fn:`Polygon::new`, :rust:variant:`~shapes::Error::TooManySides`
```

A reference names an item within the current type, within the current module, from the crate's root, or in full. A leading `~` shows only the last part of the path. The `any` role also finds Rust items.

## License

Apache 2.0

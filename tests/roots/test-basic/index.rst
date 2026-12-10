Rust Examples
=============

.. rust:module:: shapes

.. rust:struct:: Point

   A point in the plane.

   .. rust:field:: x: f64

      The x coordinate, in meters.

   .. rust:field:: y: f64

      The y coordinate, in meters.

   .. rust:const:: ORIGIN: Point

      The point at :rust:field:`x` and :rust:field:`y` zero.

.. rust:struct:: Polygon

   A shape with straight sides.

   .. rust:field:: vertices: Vec<Point>

      The vertices, in order.

   .. rust:fn:: new(vertices: Vec<Point>) -> Result<Polygon>
                async new_async(vertices: Vec<Point>) -> Result<Polygon>

      A polygon with the given vertices. Its area is :rust:fn:`Shape::area`.

      :param vertices: The vertices, in order.
      :return: The polygon, or :rust:variant:`Error::TooManySides`.

   .. rust:const:: MAX_SIDES: usize = 100

.. rust:trait:: Shape

   A shape with an area, such as a :rust:struct:`Polygon`.

   .. rust:fn:: area(&self) -> f64

      :return: The area, in square meters.

   .. rust:fn:: contains<S: Shape>(&self, other: &S) -> bool

      :param other: The other shape.
      :return: Whether the shape contains the other shape.

.. rust:enum:: Error

   An error from :rust:mod:`shapes`.

   .. rust:variant:: TooManySides(usize)

      More vertices than :rust:const:`Polygon::MAX_SIDES`.

.. rust:type:: Result<T> = std::result::Result<T, Error>

.. rust:fn:: unit_square() -> Polygon

.. rust:module:: shapes::draw

.. rust:struct:: Canvas

   A surface to draw on.

   .. rust:fn:: fill(&mut self, shape: &impl Shape, at: shapes::Point)

      Fills a shape, such as one from :rust:fn:`~shapes::unit_square`. A :rust:type:`shapes::Result`
      reports the errors.

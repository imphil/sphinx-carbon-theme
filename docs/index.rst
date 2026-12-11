Carbon Sphinx Theme
===================

A Sphinx theme implementing the `IBM Carbon Design System
<https://carbondesignsystem.com/>`_.

It uses Carbon's own packages: ``@carbon/styles`` for the UI shell (header
and side navigation) and for the design tokens, type scale and component
styles of the page content, and ``@carbon/icons``. Assets are compiled when the theme is
released, so building documentation needs nothing but Python.

.. code-block:: python

   # conf.py
   html_theme = "carbon"

.. toctree::
   :maxdepth: 2
   :caption: Using the theme

   usage

.. toctree::
   :maxdepth: 2
   :caption: Examples

   kitchen-sink/index

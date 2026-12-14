# Letter practice sheets (grade 1)

Generates one A4 printable page per letter: tracing, copying and writing on your own
(capital and lowercase), a tick box per row, and stars to colour in.

The printed sheets and the output file names are in German; code, CLI and docs are in English.

    ./generate.sh           # one PDF per letter -> out/Buchstabe-A.pdf ... Buchstabe-Z.pdf,
                            # plus out/Buchstaben-Alle.pdf with all pages (for review)
    ./generate.sh A B C     # only these letters

On first run `generate.sh` offers to create `.venv` and install reportlab.

- `glyphs.py`: letter shapes (simple print script) as strokes with a start point. Fix shapes here.
- `generate.py`: page layout and PDF generation. Texts, number of cells and rows are at the top and in `draw_page`.

// Generated Typst code from JSON
// Format: A5-portrait
// Print Ready: True

// Print-ready setup with markly
#import "@preview/markly:0.3.0"

#let markly-context = markly.setup(
  stock-width: 154mm,
  stock-height: 216mm,
  content-width: 118mm,
  content-height: 180mm,
  margin-width: 15mm,
  margin-height: 15mm,
  bleed: 3mm,
)

#show: markly.page-setup.with(markly-context)

// Document settings
#set text(font: "New Computer Modern", size: 11pt)
#set par(justify: true, leading: 0.65em)

// Cover Page
#markly.img-to-bleed(read("_DSF1519.JPG", encoding: none), markly-context)

#pagebreak()

// Page 1
// Text Page
#align(left)[
  #text(size: 18pt, weight: "bold")[
    Introduction
  ]
  #v(1em)
]

#align(left)[
  Welcome to our urban exploration journey through the city's hidden spaces. This zine captures the essence of urban decay and renewal.
]

#pagebreak()

// Page 2
// Image Page
#markly.img-to-bleed(read("_DSF3494.JPG", encoding: none), markly-context)

#align(center)[
  #text(size: 10pt, style: "italic")[
    Abandoned factory interior
  ]
]

#pagebreak()

// Page 3
// Image + Text Page
#grid(
  rows: (auto, 1fr),
  gutter: 1em,
  image("_DSF3520.JPG", width: 100%),
  [
    The contrast between old and new architecture defines our city's character. This juxtaposition tells stories of progress and preservation.
  ]
)

#pagebreak()

// Page 4
// Image Page
#markly.img-to-bleed(read("_DSF3533.JPG", encoding: none), markly-context)

#align(center)[
  #text(size: 10pt, style: "italic")[
    Street art in an alleyway
  ]
]

#pagebreak()

// Page 5
// Image + Text Page
#grid(
  columns: (1fr, 1fr),
  gutter: 1em,
  image("_DSF5599.JPG", width: 100%),
  [
    Urban exploration reveals the city's layers - each peeling wall and rusted structure has a tale to tell.
  ]
)

#pagebreak()

// Page 6
// Grid Page
#grid(
  columns: 2,
  gutter: 3mm,
  image("_DSF5728.JPG", width: 100%),
  image("_DSF5743.JPG", width: 100%),
  image("_DSF5778.JPG", width: 100%)
)

#v(0.5em)
#grid(
  columns: 2,
  gutter: 3mm,
  [#text(size: 9pt, style: "italic", fill: gray)[Rooftop view]],
  [#text(size: 9pt, style: "italic", fill: gray)[Industrial relic]],
  [#text(size: 9pt, style: "italic", fill: gray)[Nature reclaiming space]]
)

#pagebreak()

// Page 7
// Text Page
#align(left)[
  #text(size: 18pt, weight: "bold")[
    Conclusion
  ]
  #v(1em)
]

#align(left)[
  Our urban exploration journey reveals the beauty in decay and the potential in forgotten spaces. These images and words capture just a glimpse of the city's hidden stories waiting to be discovered.
]

#pagebreak()

// Back Cover
#markly.img-to-bleed(read("_DSF1519.JPG", encoding: none), markly-context)


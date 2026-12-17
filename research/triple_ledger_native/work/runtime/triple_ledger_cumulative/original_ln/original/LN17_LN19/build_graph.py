from pathlib import Path
s=Path('kernel.cpp').read_text().replace('#include "observer.hpp"','#include "observer.hpp"\n#include "graph.hpp"').replace('array<Forest,2> fs','array<Graph,2> fs');Path('graph.cpp').write_text(s)

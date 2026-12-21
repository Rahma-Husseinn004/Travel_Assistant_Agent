"""Illustrated destination scenes (inline SVG) used in place of photos.

Swap in real, licensed photographs later by pointing CITY_PHOTO at image files.
"""

_n = [0]


def uid():
    _n[0] += 1
    return f"g{_n[0]}"


def svgwrap(inner, h, r=10):
    return (f'<svg class="ill" viewBox="0 0 400 240" preserveAspectRatio="xMidYMid slice" style="display:block;width:100%;height:{h}px;border-radius:{r}px">'
            f'{inner}</svg>')


def sky(top, bot):
    i = uid()
    return (f'<defs><linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/>'
            f'<stop offset="1" stop-color="{bot}"/></linearGradient></defs><rect width="400" height="240" fill="url(#{i})"/>')


def ill(kind, h=120, r=10):
    if kind == "giza":
        s = sky("#F7D19C", "#E49A5E") + '<circle cx="318" cy="70" r="24" fill="#FDEBC4"/>'
        s += '<polygon points="110,206 196,92 290,206" fill="#D9A066"/><polygon points="196,92 290,206 232,206" fill="#B47A47"/>'
        s += '<polygon points="250,206 312,128 380,206" fill="#CE945C"/><polygon points="312,128 380,206 336,206" fill="#A86F40"/>'
        s += '<polygon points="30,206 82,150 138,206" fill="#DDA96F"/><polygon points="82,150 138,206 104,206" fill="#B9824F"/>'
        s += '<path d="M0 200 Q120 186 220 204 T400 198 V240 H0Z" fill="#E8B97C"/><path d="M0 222 Q160 208 400 226 V240 H0Z" fill="#D9A46A"/>'
    elif kind == "luxor":
        s = sky("#F4D7AA", "#E6A774") + '<rect y="196" width="400" height="44" fill="#D8AE7A"/>'
        s += '<rect x="40" y="74" width="320" height="18" fill="#B9804F"/>'
        for x in range(52, 350, 52):
            s += f'<rect x="{x}" y="92" width="26" height="106" fill="#C9915D"/><rect x="{x-5}" y="86" width="36" height="10" rx="3" fill="#B47A47"/>'
            s += f'<rect x="{x+16}" y="92" width="10" height="106" fill="#B47A47" opacity=".55"/>'
    elif kind == "aswan":
        s = sky("#BFDCDC", "#F2DDB6") + '<path d="M0 140 Q90 112 190 136 T400 126 V160 H0Z" fill="#7D9A63"/>'
        s += '<rect y="150" width="400" height="90" fill="#3F8C93"/><path d="M0 172 H400" stroke="#6FB3B5" stroke-width="2" opacity=".6"/>'
        s += '<path d="M150 190 Q200 204 252 190 L242 200 Q200 210 160 200Z" fill="#4A3A2E"/><path d="M204 188 L204 54 L262 186Z" fill="#FFF6E8"/><path d="M204 60 L176 172 L202 174Z" fill="#F1E4CC"/>'
    elif kind == "redsea":
        s = sky("#86D0CB", "#1E6C76")
        s += '<polygon points="80,0 120,0 60,240 20,240" fill="#fff" opacity=".1"/><polygon points="220,0 250,0 210,240 170,240" fill="#fff" opacity=".08"/>'
        s += '<path d="M0 206 Q60 180 120 204 T240 198 T400 204 V240 H0Z" fill="#E7C48F"/>'
        s += '<circle cx="70" cy="196" r="20" fill="#E78E6B"/><circle cx="98" cy="204" r="14" fill="#F2B27C"/><path d="M300 210 Q306 170 320 160 M312 206 Q322 182 340 178" stroke="#E07A5F" stroke-width="7" fill="none" stroke-linecap="round"/>'
        s += '<path d="M180 110 q14 -10 28 0 q-14 10 -28 0z M208 110 l8 -6 v12z" fill="#F4C95D"/><path d="M240 140 q10 -7 20 0 q-10 7 -20 0z M260 140 l6 -4 v8z" fill="#F4C95D"/>'
    elif kind == "valley":
        s = sky("#F6D9A9", "#EDB47E") + '<polygon points="0,90 70,58 130,96 200,48 280,92 350,60 400,84 400,240 0,240" fill="#C98858"/>'
        s += '<polygon points="0,140 90,110 170,150 260,118 400,150 400,240 0,240" fill="#B06F48"/><path d="M160 240 Q200 190 230 150" stroke="#E8C597" stroke-width="10" fill="none"/>'
        s += '<rect x="214" y="132" width="26" height="22" rx="3" fill="#3B2A22"/>'
    elif kind == "terraces":
        s = sky("#F6D9A9", "#E9B07B") + '<polygon points="0,60 120,30 260,46 400,24 400,170 0,170" fill="#C98858"/>'
        s += '<rect x="60" y="176" width="280" height="40" fill="#EAD3AE"/><rect x="100" y="140" width="200" height="36" fill="#F1DFC0"/><rect x="140" y="110" width="120" height="30" fill="#F6E9D2"/>'
        for x in range(70, 340, 18):
            s += f'<rect x="{x}" y="182" width="8" height="30" fill="#C9A87B"/>'
        for x in range(108, 300, 16):
            s += f'<rect x="{x}" y="146" width="7" height="26" fill="#D2B48A"/>'
        s += '<rect y="216" width="400" height="24" fill="#DDB884"/><rect x="186" y="150" width="28" height="66" fill="#E2C9A0"/>'
    elif kind == "night":
        s = sky("#14303B", "#3E5966")
        for x, y in [(40, 30), (90, 60), (150, 24), (230, 44), (300, 20), (360, 58), (330, 90)]:
            s += f'<circle cx="{x}" cy="{y}" r="1.6" fill="#FFF3D6"/>'
        s += '<rect y="196" width="400" height="44" fill="#3A3028"/><ellipse cx="200" cy="150" rx="200" ry="70" fill="#E9B670" opacity=".18"/>'
        for x in range(58, 350, 48):
            s += f'<rect x="{x}" y="96" width="24" height="102" fill="#E2A960"/><rect x="{x-4}" y="88" width="32" height="10" rx="3" fill="#C98B45"/>'
    elif kind == "balloon":
        s = sky("#F7C9A0", "#9FC6C9") + '<rect y="200" width="400" height="40" fill="#8A9A63"/>'
        for cx, cy, rr, c in [(110, 92, 34, "#C49A48"), (250, 70, 26, "#B96843"), (330, 120, 20, "#1F6F78"), (180, 140, 16, "#E07A5F")]:
            s += f'<circle cx="{cx}" cy="{cy}" r="{rr}" fill="{c}"/><path d="M{cx-rr*0.6} {cy+rr*0.75} L{cx-6} {cy+rr+14} M{cx+rr*0.6} {cy+rr*0.75} L{cx+6} {cy+rr+14}" stroke="#4A3A2E" stroke-width="1.5"/>'
            s += f'<rect x="{cx-7}" y="{cy+rr+13}" width="14" height="9" fill="#5B4636"/>'
    elif kind == "museum":
        s = sky("#EAD9BD", "#DDBE92") + '<polygon points="20,200 200,70 380,200" fill="#D6BE96"/>'
        for x in range(60, 360, 30):
            s += f'<path d="M{x} 200 L200 70" stroke="#C4A878" stroke-width="1.5"/>'
        s += '<rect y="200" width="400" height="40" fill="#C9A776"/><rect x="170" y="150" width="60" height="50" fill="#9B7B52"/>'
    elif kind == "alex":
        s = sky("#CFE3E4", "#F2DFC0") + '<rect y="160" width="400" height="80" fill="#4B97A0"/>'
        s += '<rect x="150" y="96" width="120" height="66" fill="#C7A27A"/><rect x="190" y="70" width="40" height="30" fill="#B58F66"/><rect x="140" y="88" width="14" height="74" fill="#B58F66"/><rect x="266" y="88" width="14" height="74" fill="#B58F66"/>'
    elif kind == "cairo":
        s = sky("#F3D2A2", "#E1A576") + '<rect y="190" width="400" height="50" fill="#B98A62"/>'
        s += '<path d="M130 190 V130 Q170 92 210 130 V190Z" fill="#A9774E"/><rect x="104" y="70" width="10" height="120" fill="#A9774E"/><rect x="226" y="62" width="10" height="128" fill="#A9774E"/>'
        s += '<rect x="250" y="140" width="110" height="50" fill="#C39467"/><rect x="40" y="150" width="60" height="40" fill="#C39467"/>'
    elif kind == "desert":
        s = sky("#F6DDB4", "#EDBF85") + '<path d="M0 170 Q100 140 200 166 T400 156 V240 H0Z" fill="#EBCB96"/>'
        s += '<path d="M0 200 Q140 178 260 204 T400 196 V240 H0Z" fill="#E0B57A"/>'
        for x, h in [(80, 46), (150, 30), (290, 54), (340, 34)]:
            s += (f'<path d="M{x-10} 186 Q{x-14} {186-h} {x} {182-h} Q{x+18} {186-h} {x+12} 186Z" fill="#F7F3EA"/>'
                  f'<ellipse cx="{x+1}" cy="{186-h}" rx="20" ry="9" fill="#FBF8F0"/>')
        s += '<circle cx="320" cy="58" r="20" fill="#FDF0CF"/>'
    else:
        s = sky("#EEE", "#CCC")
    return svgwrap(s, h, r)


CITY_SCENE = {"Giza": "giza", "Cairo": "cairo", "Alexandria": "alex", "Luxor": "luxor", "Aswan": "aswan",
              "Abu Simbel": "valley", "Kom Ombo": "luxor", "Edfu": "luxor", "Hurghada": "redsea", "El Gouna": "redsea",
              "Marsa Alam": "redsea", "Sharm El Sheikh": "redsea", "Dahab": "redsea", "St. Catherine": "valley",
              "Nuweiba": "valley", "Siwa": "desert", "Bahariya": "desert", "Fayoum": "desert"}
PLACE_SCENE = {"gem": "museum", "egyptian_museum": "museum", "nmec": "museum", "luxor_museum": "museum",
               "valley_kings": "valley", "hatshepsut": "terraces", "luxor_temple": "night", "luxor_balloon": "balloon",
               "khan_el_khalili": "cairo", "al_muizz": "cairo", "citadel": "cairo", "giza_pyramids": "giza",
               "great_pyramid_inside": "giza", "saqqara": "giza", "dahshur": "giza"}


def scene_for_place(place: dict) -> str:
    return PLACE_SCENE.get(place["id"], CITY_SCENE.get(place["city"], "giza"))

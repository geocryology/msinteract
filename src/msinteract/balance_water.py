from groundmodel import SoilColumn, Layer
"""Cap SVS2 initial soil water (WSOIL + ISOIL) at the porosity SVS2 will compute.

Porosity follows the SVS2 supplement (Vionnet et al., 2025, GMD, Eq. S26):
    wsat = 0.489 - 0.00126 * SAND        (SAND in %)
Valid only with the organic-matter option OFF (the default). With it on, wsat is a
mineral/organic blend and this cap is too low for organic layers.

Strategy: total water (liquid-equivalent) is conserved where possible, capped at wsat,
and put entirely into WSOIL with ISOIL = 0. Re-partition liquid/ice afterwards with
the temperature-based equilibration script.
"""

RHOW = 1000.0
RHOICE = 917.0
RI = RHOICE / RHOW          # ice volume -> liquid-equivalent volume

# How ISOIL is stored. The SVS2 supplement's heat-capacity term (wice * cice * rho_ice)
# suggests ice VOLUME fraction (False). ISBA-heritage code often stores it as
# liquid-equivalent (True). CHECK THIS in your SVS2 source before trusting the totals.
ICE_AS_LIQUID_EQUIVALENT = False

ORGANIC_OPTION_ON = False   # set True only if your run uses the SVS2 organic-matter option
WSOIL_MIN = 0.001           # floor on liquid content (m3/m3); ISBA uses ~0.001 -- check your build
MARGIN = 0.0                # optional headroom below wsat (m3/m3), e.g. 0.005 for the equilibration step

SAND_KEY = 'svs2::sand'
WSOIL_KEY = 'svs2::wsoil'
ISOIL_KEY = 'svs2::isoil'


def balance_water(column: "SoilColumn"):
    """Ensure WSOIL + ISOIL is consistent with SVS2's porosity for every layer."""
    if ORGANIC_OPTION_ON:
        raise NotImplementedError("wsat with the SVS2 organic-matter option is not implemented")
    for i, layer in enumerate(column.layers):
        balance_water_layer(layer, layer_index=i)


def balance_water_layer(layer: "Layer", layer_index: int):
    sand = layer.extract(SAND_KEY)
    wsoil = layer.extract(WSOIL_KEY)
    isoil = layer.extract(ISOIL_KEY)

    if sand is None or wsoil is None or isoil is None:
        import pdb;pdb.set_trace()
        return
    if not 0.0 <= sand <= 100.0:
        raise ValueError(f"SAND={sand} in layer {layer_index} outside 0-100 %")

    cap = wsat_mineral(sand) - MARGIN

    ice_le = max(isoil, 0.0) * (1.0 if ICE_AS_LIQUID_EQUIVALENT else RI)
    total = max(wsoil, 0.0) + ice_le          # liquid-equivalent

    new_wsoil = min(max(total, WSOIL_MIN), cap)
    _set(layer, wsoil=new_wsoil, isoil=0.0)


def wsat_mineral(sand):
    return 0.489 - 0.00126 * sand


def _set(layer, wsoil, isoil):
    layer.set_property(WSOIL_KEY, wsoil)
    layer.set_property(ISOIL_KEY, isoil)
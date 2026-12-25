"""Chat V1's packs for the no-AI Draft writer; proven_specs_p1 calls specs(module) for every Draft run."""


def specs(module):
    import app_shop
    import planner_2027_shop
    return planner_2027_shop.specs(module) + app_shop.specs(module)

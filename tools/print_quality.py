"""Conservative print size calculation; no upscaling or cropping."""
def effective_dpi(px_w, px_h, cm_w, cm_h):
    if min(px_w, px_h, cm_w, cm_h) <= 0:
        raise ValueError('Dimensions must be positive')
    return min(px_w / cm_w, px_h / cm_h) * 2.54

def eligible(px_w, px_h, cm_w, cm_h, minimum=150):
    return effective_dpi(px_w, px_h, cm_w, cm_h) >= minimum

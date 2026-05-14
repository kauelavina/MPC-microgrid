from scipy.interpolate import interp1d

def interpolate_series(t_source, values, t_target):

    f = interp1d(
        t_source,
        values,
        kind="linear",
        bounds_error=False,
        fill_value=(values[0], values[-1])
    )

    return f(t_target)
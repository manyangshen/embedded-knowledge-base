"""Calculate the DC resistance of ideal parallel CAN terminations."""


def termination_ohms(*resistors):
    conductance = sum(1 / resistance for resistance in resistors)
    return 1 / conductance if conductance else float("inf")


if __name__ == "__main__":
    for resistors, expected in (
        ((120, 120), 60),
        ((120,), 120),
        ((), float("inf")),
        ((120, 120, 120), 40),
    ):
        result = termination_ohms(*resistors)
        assert result == expected, (resistors, result)
        print(f"{len(resistors)} terminations: {result:g} ohm")

from closureimpact.closures import Exchange

from ._csv import CSVVolumeLoader


class PSXLoader(CSVVolumeLoader):
    exchange = Exchange.PSX
    currency = "PKR"

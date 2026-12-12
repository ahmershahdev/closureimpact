# What these estimates can tell us

ClosureImpact asks whether trading volume shifts to nearby sessions or other exchanges after a market closure. It compares the volume people actually traded with what the model expected for an ordinary day.

## A wide range leaves the direction uncertain

After the PSX Iqbal Day closure, the estimate was about 39% above forecast. The prediction interval stretched from about 14% below forecast to 126% above it. The data therefore leave room for both a drop and a rise. The number in the middle is only one part of the result. [PSX case study](results/psx-iqbal-day-2022.md)

## A closure can coincide with other changes

A holiday, policy announcement, or economic news can change how much people trade on the surrounding days. The comparison methods use exchanges that stayed open to account for some changes, but those exchanges can react to the same news. They can also be affected by the closure itself. The model checks help reveal when a comparison behaves this way. [Comparison workflow](comparisons.md)

## Some checks need more data

The PSX case uses public market reports, including rounded market-wide counts where the reports omitted the exact Ready Market volume. Its short series leaves several checks unavailable. The project uses synthetic markets to verify the methods against a known effect. More evidence from actual exchanges would help assess how well the methods generalize. [Data sources](data.md) · [Robustness checks](robustness.md)

## Market totals cannot follow an order

Extra activity on another exchange is consistent with trading moving there, but market totals cannot trace individual orders. A shortfall at the end of the study means the activity was unrecovered within the dates and markets observed. Some trading could happen later or elsewhere. [Volume accounting](robustness.md#where-activity-went-in-the-synthetic-accounting-case)

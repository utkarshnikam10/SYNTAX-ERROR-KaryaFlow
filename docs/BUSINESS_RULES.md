# Business rules

- Job numbers are scoped to their organization. Ownership is checked from the authenticated browser session, never a submitted tenant ID.
- Production is a positive integer and cannot exceed remaining ordered units. Rejected units are explicit and range from zero to the produced count. Accepted units equal the difference.
- Only accepted units enter sellable inventory. The movement ledger records the addition, and a dispatch reservation moves units from available to reserved. A prepared dispatch never means shipped.
- Invoice quantities are the authorized accepted units. Rates come from the same work order, using Decimal. The invoice snapshots customer, product, quantity and rate. It is a draft and carries no GST claim.
- Plan version and order snapshot must match at confirmation. Cancellation and failed execution leave business records unchanged. A retry of a successfully confirmed plan is idempotent.
- An eligible reversal compensates only the latest allocation for its order and preserves historical batch, dispatch, invoice, movement and audit records. Unsafe requests explain why they cannot be reversed.

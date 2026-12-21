import streamlit as st
from lib import setup, q

setup("Data quality (M1)", "🧹")
st.caption("Every count below is computed by sql/99_checks/01_dq_issue_log.sql from the raw files.")
log = q("select * from dq_issue_log order by step")
st.dataframe(log, hide_index=True, use_container_width=True)
c = st.columns(3)
c[0].metric("Raw rows", f"{log.rows_before.iloc[0]:,}")
c[1].metric("Real orders (after steps 1-5)", f"{log.rows_after.iloc[4]:,}")
c[2].metric("Delivered orders used for margin", f"{log.rows_after.iloc[5]:,}")
st.subheader("Integrity checks (should all be 0)")
st.dataframe(q("from dq_integrity_checks"), hide_index=True, use_container_width=True)
st.markdown("""
**Why the order of fixes matters:** duplicate pairs differ only in city spelling and time zone, so the city and time-zone
fixes must run *before* de-duplication, or the pairs look different and both survive.

**Why refunds go to the original order:** every refund row is stamped exactly 6 hours after its order. A refund for a
1 AM order would otherwise be booked at 7 AM, making night look better and morning worse than reality.
""")

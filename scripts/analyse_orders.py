#!/usr/bin/env python3
"""The Hidden Revenue Audit, by Biju Nambiar: order-data analysis.

Reads an order export (CSV or Excel), keeps only the columns it needs, turns
any email or phone used as a customer ID into an anonymous code, and writes
summary.json plus four charts to the output folder.

Example:
  python analyse_orders.py orders.csv --out audit_out
  python analyse_orders.py orders.xlsx --customer "Email" --order "Name" \
      --date "Created at" --value "Total" --category "Lineitem name" \
      --status "Financial Status" --currency "₹"

Every column argument is optional: the script guesses common names
(Shopify, WooCommerce, Unicommerce, generic) and reports what it used.
"""
import argparse, hashlib, json, os, re, sys
import numpy as np
import pandas as pd

GUESS = {
    'customer': ['customer_id', 'customer id', 'customer', 'customer_hash', 'email', 'customer email',
                 'billing email', 'phone', 'mobile', 'customer phone', 'user_id', 'user id'],
    'order': ['order_id', 'order id', 'order', 'order number', 'order no', 'name', 'invoice', 'invoice no'],
    'date': ['order_date', 'order date', 'created at', 'created_at', 'date', 'order created', 'invoice date', 'paid at'],
    'value': ['order_value', 'order value', 'net sales', 'total', 'order total', 'grand total', 'amount',
              'net amount', 'revenue', 'subtotal'],
    'category': ['category', 'product category', 'product_type', 'product type', 'lineitem name', 'product', 'sku'],
    'status': ['status', 'order status', 'financial status', 'financial_status'],
}
EXCLUDE_STATUS = r'cancel|refund|void|return|rto|fail'


def find(cols, wanted, given):
    if given:
        if given not in cols:
            sys.exit(f"Column '{given}' not found. Columns are: {list(cols)}")
        return given
    low = {c.lower().strip(): c for c in cols}
    for w in wanted:
        if w in low:
            return low[w]
    return None


def anon(series):
    """One-way code for IDs that look like emails or phone numbers."""
    s = series.fillna('').astype(str).str.strip().str.lower()
    looks_personal = s.str.contains('@').mean() > 0.2 or s.str.replace(r'[^0-9]', '', regex=True).str.len().between(10, 13).mean() > 0.5
    if not looks_personal:
        return s, False
    salt = os.urandom(8).hex()
    return s.map(lambda x: hashlib.sha256((salt + x).encode()).hexdigest()[:12] if isinstance(x, str) and x not in ('', 'nan', 'none') else ''), True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('input')
    for k in GUESS:
        ap.add_argument('--' + k)
    ap.add_argument('--currency', default='₹')
    ap.add_argument('--as-of', help='Analysis date (YYYY-MM-DD). Default: last order date.')
    ap.add_argument('--out', default='audit_out')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    raw = pd.read_excel(a.input) if a.input.lower().endswith(('.xlsx', '.xls')) else pd.read_csv(a.input, low_memory=False)
    cols = {k: find(raw.columns, GUESS[k], getattr(a, k)) for k in GUESS}
    for need in ('customer', 'date', 'value'):
        if not cols[need]:
            sys.exit(f"Could not find a {need} column. Pass --{need}. Columns are: {list(raw.columns)}")

    used = [c for c in cols.values() if c]
    dropped = [c for c in raw.columns if c not in used]
    df = raw[used].copy()
    df.columns = [k for k, c in cols.items() if c]
    del raw

    df['customer'], anonymised = anon(df['customer'])
    if 'order' not in df:
        df['order'] = np.arange(len(df)).astype(str)
    df['date'] = pd.to_datetime(df['date'], errors='coerce', utc=True).dt.tz_localize(None).dt.normalize()
    df['value'] = pd.to_numeric(df['value'].astype(str).str.replace(r'[^0-9.\-]', '', regex=True), errors='coerce')

    rows_in = len(df)
    # Line-item exports repeat the order: collapse to one row per order.
    agg = {'customer': 'first', 'date': 'min', 'value': 'max'}
    if 'status' in df: agg['status'] = 'first'
    cats = None
    if 'category' in df:
        cats = df.dropna(subset=['category']).groupby('order')['category'].agg(lambda s: sorted(set(map(str, s))))
    o = df.groupby('order', sort=False).agg(agg)
    if cats is not None:
        o['categories'] = cats.reindex(o.index)

    health = {'rows_in_file': int(rows_in), 'orders_found': int(len(o))}
    if 'status' in o:
        bad = o['status'].astype(str).str.contains(EXCLUDE_STATUS, case=False, na=False)
        health['orders_excluded_cancelled_or_refunded'] = int(bad.sum())
        o = o[~bad]
    health['orders_missing_date'] = int(o['date'].isna().sum())
    health['orders_zero_or_negative_value'] = int((o['value'].fillna(0) <= 0).sum())
    o = o[o['date'].notna() & (o['value'] > 0)]
    guest = o['customer'].isin(['', 'nan', 'none']) | o['customer'].isna()
    health['orders_without_customer_id'] = int(guest.sum())
    health['share_orders_without_customer_id'] = round(float(guest.mean()), 4) if len(o) else 0
    o = o[~guest].copy()
    if o.empty:
        sys.exit('No usable orders after cleaning.')

    as_of = pd.Timestamp(a.as_of) if a.as_of else o['date'].max()
    o = o[o['date'] <= as_of].sort_values(['customer', 'date'])
    o['n'] = o.groupby('customer').cumcount() + 1
    o['prev'] = o.groupby('customer')['date'].shift()
    o['gap'] = (o['date'] - o['prev']).dt.days

    cust = o.groupby('customer').agg(first=('date', 'min'), last=('date', 'max'), orders=('n', 'max'), revenue=('value', 'sum'))
    cust['days_since_last'] = (as_of - cust['last']).dt.days
    cust['age'] = (as_of - cust['first']).dt.days
    N = len(cust); R = float(o['value'].sum())

    health.update({'orders_analysed': int(len(o)), 'customers': int(N), 'first_order': str(o['date'].min().date()),
                   'last_order': str(o['date'].max().date()), 'as_of': str(as_of.date()),
                   'months_covered': round((o['date'].max() - o['date'].min()).days / 30.44, 1),
                   'customer_id_anonymised_here': anonymised, 'columns_used': {k: v for k, v in cols.items() if v},
                   'columns_ignored': len(dropped)})

    first = o[o['n'] == 1]; second = o[o['n'] == 2]; repeat = o[o['n'] >= 2]
    basics = {
        'revenue': round(R, 2), 'orders': int(len(o)), 'customers': int(N),
        'orders_per_customer': round(len(o) / N, 2),
        'share_customers_2plus_orders': round(float((cust['orders'] >= 2).mean()), 4),
        'share_revenue_from_repeat_orders': round(float(repeat['value'].sum() / R), 4),
        'avg_first_order_value': round(float(first['value'].mean()), 2),
        'avg_second_order_value': round(float(second['value'].mean()), 2) if len(second) else None,
        'avg_repeat_order_value': round(float(repeat['value'].mean()), 2) if len(repeat) else None,
    }

    # Second purchase: only customers old enough to have had the chance.
    sp = {}
    first_dates = cust['first']; sec = second.set_index('customer')['date']
    days_to_2 = (sec - first_dates.reindex(sec.index)).dt.days
    for w in (30, 60, 90, 180, 365):
        elig = cust.index[cust['age'] >= w]
        if len(elig) >= 50:
            hit = days_to_2.reindex(elig).le(w).sum()
            sp[f'within_{w}_days'] = {'rate': round(float(hit / len(elig)), 4), 'customers_eligible': int(len(elig))}
    q = days_to_2.quantile([.25, .5, .75, .9]) if len(days_to_2) else None
    sp['days_to_second_order'] = None if q is None else {'p25': int(q[.25]), 'median': int(q[.5]), 'p75': int(q[.75]), 'p90': int(q[.9])}

    gaps = o['gap'].dropna()
    lapse = int(max(90, gaps.quantile(.9))) if len(gaps) else 180
    med2 = sp['days_to_second_order']['median'] if sp['days_to_second_order'] else 60

    # Monthly cohorts, months 1-12 after the first order.
    o['cm'] = o.groupby('customer')['date'].transform('min').dt.to_period('M')
    o['k'] = (o['date'].dt.to_period('M') - o['cm']).apply(lambda x: x.n)
    size = o[o['n'] == 1].groupby('cm').size()
    act = o[o['k'].between(1, 12)].groupby(['cm', 'k'])['customer'].nunique().unstack(fill_value=0)
    ret = act.div(size, axis=0).reindex(size.index)
    last_full = as_of.to_period('M') - 1
    for cm in ret.index:
        for k in ret.columns:
            if cm + k > last_full:
                ret.loc[cm, k] = np.nan
    ret = ret.dropna(how='all').tail(18)
    cohorts = {str(cm): {'customers': int(size[cm]), **{f'm{k}': (None if pd.isna(v) else round(float(v), 4)) for k, v in row.items()}} for cm, row in ret.iterrows()}

    # RFM segments.
    srt = cust.sort_values(['days_since_last', 'first', 'revenue', 'orders'], kind='mergesort')
    pos = pd.Series(np.arange(1, len(srt) + 1), index=srt.index).reindex(cust.index)
    rq = pd.qcut(pos, 5, labels=[5, 4, 3, 2, 1]).astype(int)
    fq = cust['orders'].clip(upper=5)
    def seg(r, f):
        if r >= 4 and f >= 4: return 'Champions'
        if r >= 3 and f >= 3: return 'Loyal'
        if r >= 4 and f >= 2: return 'Potential loyalists'
        if r >= 4: return 'New'
        if r == 3 and f == 1: return 'Promising'
        if r == 3: return 'Need attention'
        if f >= 4: return "Can't lose"
        if f >= 2: return 'At risk'
        if r == 2: return 'Hibernating'
        return 'Lost'
    cust['segment'] = [seg(r, f) for r, f in zip(rq, fq)]
    order_seg = ['Champions', 'Loyal', 'Potential loyalists', 'New', 'Promising', 'Need attention', 'At risk', "Can't lose", 'Hibernating', 'Lost']
    sg = cust.groupby('segment').agg(customers=('orders', 'size'), revenue=('revenue', 'sum'), avg_orders=('orders', 'mean'), avg_days_since_last=('days_since_last', 'mean')).reindex(order_seg).dropna(how='all')
    segments = {s: {'customers': int(r.customers), 'share_customers': round(r.customers / N, 4), 'revenue': round(float(r.revenue), 2),
                    'share_revenue': round(float(r.revenue) / R, 4), 'avg_orders': round(float(r.avg_orders), 2),
                    'avg_days_since_last': int(r.avg_days_since_last)} for s, r in sg.iterrows()}

    # Hidden revenue pots: counts are facts, values are scenarios.
    aov2 = basics['avg_second_order_value'] or basics['avg_first_order_value']
    one = cust[cust['orders'] == 1]
    in_window = one[(one['age'] >= med2) & (one['age'] <= lapse)]
    past_window = one[one['age'] > lapse]
    lapsed = cust[(cust['orders'] >= 2) & (cust['days_since_last'] > lapse)]
    lapsed_aov = float(o[o['customer'].isin(lapsed.index)]['value'].mean()) if len(lapsed) else 0
    newm = cust['first'].dt.to_period('M').value_counts().sort_index()
    newm = newm[newm.index <= last_full].tail(6)
    monthly_new = float(newm.mean()) if len(newm) else 0.0
    pots = {
        'second_purchase': {'customers': int(len(in_window)), 'definition': f'one order, first order {med2}-{lapse} days ago',
                             'value_per_extra_order': round(aov2, 2),
                             'scenarios': {f'{p}pt': round(len(in_window) * p / 100 * aov2, 2) for p in (2, 5, 10)},
                             'new_customers_per_month_last_6_full_months': round(monthly_new, 1),
                             'yearly_value_of_lifting_second_purchase_rate': {f'{p}pt': round(monthly_new * 12 * p / 100 * aov2, 2) for p in (2, 5, 10)}},
        'win_back': {'customers': int(len(lapsed)), 'definition': f'2+ orders, none in the last {lapse} days',
                     'value_per_extra_order': round(lapsed_aov, 2),
                     'scenarios': {f'{p}pct': round(len(lapsed) * p / 100 * lapsed_aov, 2) for p in (3, 5, 10)}},
        'one_time_past_window': {'customers': int(len(past_window)), 'definition': f'one order, more than {lapse} days ago',
                                 'note': 'Least likely to return. Test a single low-cost message before spending more.'},
    }
    if cats is not None and len(second):
        f1 = o[o['n'] == 1].set_index('customer')['categories']; f2 = o[o['n'] == 2].set_index('customer')['categories']
        pairs = {}
        for c in f2.index:
            for x in (f1.get(c) or [])[:3]:
                for y in (f2.get(c) or [])[:3]:
                    pairs[(x, y)] = pairs.get((x, y), 0) + 1
        top = sorted(pairs.items(), key=lambda kv: -kv[1])[:8]
        firsts = one.index
        fcat = f1.reindex(firsts).dropna()
        pots['next_product'] = {'top_first_to_second': [{'first': x, 'second': y, 'customers': n} for (x, y), n in top],
                                'one_time_buyers_by_first_category': {k: int(v) for k, v in pd.Series([c[0] for c in fcat if c]).value_counts().head(8).items()}}

    summary = {'currency': a.currency, 'health': health, 'basics': basics, 'second_purchase': sp,
               'lapse_threshold_days': lapse, 'cohorts': cohorts, 'segments': segments, 'hidden_revenue': pots}
    json.dump(summary, open(os.path.join(a.out, 'summary.json'), 'w'), indent=1, ensure_ascii=False)

    charts(o, cust, days_to_2, ret, sg, pots, a.currency, a.out)
    print(json.dumps({'health': health, 'basics': basics, 'second_purchase': sp, 'lapse_threshold_days': lapse}, indent=1, ensure_ascii=False))
    print('Wrote', os.path.join(a.out, 'summary.json'), 'and 4 charts')


def charts(o, cust, d2, ret, sg, pots, cur, out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    T, G, K = '#0F6B5C', '#B8C4C1', '#1C1C1A'
    plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.edgecolor': '#888'})
    # 1. Second-purchase curve
    elig = cust[cust['age'] >= 365].index
    if len(elig) < 50: elig = cust.index
    xs = np.arange(0, 366)
    v = d2.reindex(elig).dropna().values
    ys = [(v <= x).sum() / len(elig) * 100 for x in xs]
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.plot(xs, ys, color=T, lw=2.2)
    ax.set_xlabel('Days since first order'); ax.set_ylabel('% with a second order')
    ax.set_title('How fast first-time buyers come back', loc='left', fontsize=11, color=K)
    ax.grid(axis='y', color='#eee')
    fig.tight_layout(); fig.savefig(os.path.join(out, 'second_purchase_curve.png'), dpi=180); plt.close(fig)
    # 2. Cohort heatmap
    if len(ret):
        fig, ax = plt.subplots(figsize=(7.4, 0.32 * len(ret) + 1.2))
        m = ret.values.astype(float) * 100
        ax.imshow(np.nan_to_num(m, nan=-1), cmap=matplotlib.colors.LinearSegmentedColormap.from_list('t', ['#FFFFFF', '#CFE6E0', T]), vmin=0, vmax=max(10, np.nanmax(m)), aspect='auto')
        for i in range(m.shape[0]):
            for j in range(m.shape[1]):
                if not np.isnan(m[i, j]):
                    ax.text(j, i, f'{m[i, j]:.0f}', ha='center', va='center', fontsize=7, color='white' if m[i, j] > np.nanmax(m) * .6 else K)
        ax.set_xticks(range(len(ret.columns))); ax.set_xticklabels([f'M{k}' for k in ret.columns], fontsize=8)
        ax.set_yticks(range(len(ret))); ax.set_yticklabels([str(p) for p in ret.index], fontsize=8)
        ax.set_title('% of each month\'s new customers who ordered again, by month after their first order', loc='left', fontsize=10, color=K)
        for s in ax.spines.values(): s.set_visible(False)
        fig.tight_layout(); fig.savefig(os.path.join(out, 'cohort_heatmap.png'), dpi=180); plt.close(fig)
    # 3. Segments
    s = sg['customers'][::-1]
    fig, ax = plt.subplots(figsize=(7, 3.8))
    risky = {'At risk', "Can't lose", 'Hibernating', 'Lost'}
    ax.barh(s.index, s.values, color=[G if i in risky else T for i in s.index])
    for i, val in enumerate(s.values): ax.text(val, i, f' {val:,}', va='center', fontsize=8)
    ax.set_title('Customers by segment (grey = slipping away)', loc='left', fontsize=11, color=K)
    ax.set_xlabel('Customers')
    fig.tight_layout(); fig.savefig(os.path.join(out, 'segments.png'), dpi=180); plt.close(fig)
    # 4. Hidden revenue scenarios
    labels, vals = [], []
    for k, p in pots['second_purchase']['scenarios'].items(): labels.append(f'Second purchase +{k[:-2]} pts'); vals.append(p)
    for k, p in pots['win_back']['scenarios'].items(): labels.append(f'Win back {k[:-3]}%'); vals.append(p)
    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.barh(labels[::-1], vals[::-1], color=T)
    for i, val in enumerate(vals[::-1]): ax.text(val, i, f' {cur}{val:,.0f}', va='center', fontsize=8)
    ax.set_title('What each scenario would be worth (one extra order each)', loc='left', fontsize=11, color=K)
    ax.set_xticks([])
    fig.tight_layout(); fig.savefig(os.path.join(out, 'hidden_revenue.png'), dpi=180); plt.close(fig)


if __name__ == '__main__':
    main()

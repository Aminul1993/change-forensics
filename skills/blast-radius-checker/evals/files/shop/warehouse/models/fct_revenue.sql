select
    date(created_at) as day,
    count(*) as orders,
    sum(coalesce(total_amount, 0)) as revenue
from {{ ref('stg_orders') }}
where status = 'completed'
group by 1

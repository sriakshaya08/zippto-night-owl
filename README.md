# 🌙 Zippto Night Owl
### Are late-night orders making or losing money?

## 📌 Project Overview

Zippto is a 10-minute grocery delivery platform that launched midnight–4 AM delivery across four cities.

This project analyses whether late-night delivery is financially sustainable or whether it creates losses despite increasing customer engagement.

The analysis uses 16 weeks of order data, customer information, refund records, delivery costs and a randomized free-delivery experiment.

## 🎯 Business Objectives

- Evaluate day versus night order performance.
- Calculate revenue and contribution margins.
- Understand customer repeat behaviour.
- Analyse the impact of free delivery.
- Identify cities where night delivery is profitable or loss-making.
- Recommend strategies to improve night operations.

## 🛠️ Tools and Technologies

- Python
- Pandas
- NumPy
- Matplotlib
- Streamlit
- Google Colab
- GitHub
- Render

## 🧹 Data Cleaning

The dataset was cleaned through the following steps:

- Removed 3,702 duplicate order rows.
- Standardized 13 inconsistent city labels into four cities.
- Converted 102,224 UTC timestamps into IST.
- Excluded 900 test orders.
- Excluded cancelled orders from delivered-order analysis.
- Preserved refund transactions separately for refund calculations.

## 📊 Key Findings

| Metric | Result |
|---|---:|
| Delivered orders after cleaning | 316,981 |
| Delivered orders since launch | 173,726 |
| Night order share | 16.89% |
| Night average order value | ₹475.08 |
| Day average order value | ₹575.30 |
| Night on-time delivery | 80.31% |
| Day on-time delivery | 66.58% |
| Night repeat rate | 85.72% |
| Night refund rate | 3.71% |
| Day refund rate | 1.66% |
| Night contribution per order | -₹21.52 |
| Day contribution per order | ₹97.17 |

## 🧪 Free-Delivery Experiment

The experiment compared customers assigned to free delivery with a control group.

| Metric | Control | Free Delivery |
|---|---:|---:|
| Assigned users | 20,902 | 21,098 |
| Night orders | 13,589 | 15,754 |
| Night orders per user | 0.6501 | 0.7467 |
| Conversion rate | 89.46% | 89.50% |
| AOV | ₹558.15 | ₹558.59 |

Free delivery increased night orders per assigned user by **14.85%**.

However, the contribution margin was lower in the free-delivery group. The uplift also declined over the eight-week period.

## 💡 Business Recommendation

Continue night delivery selectively, but discontinue blanket free delivery.

Recommended actions:

1. Introduce targeted promotions instead of blanket discounts.
2. Set minimum order values for promotional eligibility.
3. Optimize rider and store operating costs.
4. Review night operations in Hyderabad and Gurugram.
5. Monitor repeat rate, refund rate and contribution margin.

## 📈 Interactive Dashboard

Explore the deployed Streamlit dashboard:

https://zippto-night-owl-9n5d.onrender.com

The dashboard includes:
- Business overview and KPIs
- Day versus night comparison
- City-wise performance
- Hourly and weekly order trends
- Experiment analysis
- Order-level details
- Business recommendations

## 📁 Repository Contents

- `app.py` – Streamlit dashboard application
- `requirements.txt` – Python dependencies
- `orders_part_1.csv

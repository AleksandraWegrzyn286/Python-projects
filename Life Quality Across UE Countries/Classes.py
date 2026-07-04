import pandas as pd
import json, io, ssl, os
from urllib.request import urlopen
import streamlit as st
from abc import ABC, abstractmethod
import time
from functools import wraps
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
import plotly.express as px
import plotly.graph_objects as go
import altair as alt
from Style import Style

def measure_time(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        end = time.time()
        st.info(f"Fetching time: {end - start:.2f}s")
        return result
    return wrapper

class DataManager:
    default_data = "life_quality_data.xlsx"

    def __init__(self):
        self.df = pd.DataFrame()

    def load_default(self):

        if os.path.exists(self.default_data):
            self.df = pd.read_excel(self.default_data)
            self.df = self.rename_columns(self.df)

        return self.df

    def load_uploaded(self, uploaded_file):

        if uploaded_file:
            try:
                if uploaded_file.name.endswith(".csv"):
                    self.df = pd.read_csv(uploaded_file, sep = None, engine = 'python')
                else:
                    self.df = pd.read_excel(uploaded_file)
            except Exception as e:
                raise e
        return self.df

    def clean_data(self, df):

        df = df.copy()

        european_countries = [
            "Albania","Andorra","Armenia","Austria","Azerbaijan","Belarus","Belgium",
            "Bosnia and Herzegovina","Bulgaria","Croatia","Cyprus","Czechia","Denmark",
            "Estonia","Finland","France","Georgia","Germany","Greece","Hungary","Iceland",
            "Ireland","Italy","Kazakhstan","Kosovo","Latvia","Liechtenstein","Lithuania",
            "Luxembourg","Malta","Moldova","Monaco","Montenegro","Netherlands","North Macedonia",
            "Norway","Poland","Portugal","Romania","Russian Federation","San Marino","Serbia",
            "Slovakia","Slovenia","Spain","Sweden","Switzerland","Turkey","Ukraine",
            "United Kingdom","Vatican City"
        ]

        df = df[df["Country"].isin(european_countries)].copy()
        df = df.sort_values(["Country","Year"]).drop_duplicates(subset = ["Country","Year"])
        indicator_cols = [c for c in df.columns if c not in ["Country","Year"]]
        df[indicator_cols] = df.groupby("Country")[indicator_cols].transform(lambda x: x.fillna(x.mean()))
        regional_means = df.groupby('Year')[indicator_cols].transform('mean')
        df[indicator_cols] = df[indicator_cols].fillna(regional_means)
        df[indicator_cols] = df[indicator_cols].round(1)
        return df.reset_index(drop=True)

    @staticmethod
    def rename_columns(df):
        column_names = {
            "SP.POP.TOTL": "Population",
            "SL.UEM.TOTL.ZS": "Unemployment",
            "NY.GDP.PCAP.PP.KD": "GDP per capita",
            "SP.DYN.IMRT.IN": "Mortality rate",
            "SP.DYN.LE00.IN": "Life expectancy",
            "SP.DYN.CBRT.IN": "Birth rate",
            "AG.LND.FRST.ZS": "Forest area",
            "EN.GHG.CO2.PC.CE.AR5": "CO2 emission",
            "FP.CPI.TOTL.ZG": "Inflation"
        }
        return df.rename(columns = column_names)

    @staticmethod
    def get_short_names():
        return {
            "Population": "POP",
            "Unemployment": "UNEMP",
            "GDP per capita": "GDPc",
            "Mortality rate": "IMRT",
            "Life expectancy": "LEXP",
            "Birth rate": "BRT",
            "Forest area": "FRST",
            "CO2 emission": "CO2",
            "Inflation": "INFL"
        }

class DataProvider(ABC):
    @abstractmethod
    def fetch_data(self, start_year, end_year):
        pass

class WorldBankService(DataProvider):
    def __init__(self):
        self.base_url = "https://api.worldbank.org/v2"
        self.indicators = {
            "SP.POP.TOTL": "Population",
            "SL.UEM.TOTL.ZS": "Unemployment",
            "NY.GDP.PCAP.PP.KD": "GDP per capita",
            "SP.DYN.IMRT.IN": "Mortality rate",
            "SP.DYN.LE00.IN": "Life expectancy",
            "SP.DYN.CBRT.IN": "Birth rate",
            "AG.LND.FRST.ZS": "Forest area",
            "EN.GHG.CO2.PC.CE.AR5": "CO2 emission",
            "FP.CPI.TOTL.ZG": "Inflation"
        }

    def fetch_indicator_data(self, indicator_code, start_year, end_year):
        url = f"{self.base_url}/country/all/indicator/{indicator_code}?date={start_year}:{end_year}&format=json&per_page=30000"
        context = ssl._create_unverified_context()
        try:
            with urlopen(url, context = context) as response:
                raw_data = json.loads(response.read())
                return raw_data[1] if len(raw_data) > 1 and raw_data[1] else []
        except Exception as e:
            st.error(f"Błąd API ({indicator_code}): {e}")
            return []

    @measure_time
    def fetch_data(self, start_year = 2015, end_year = 2024):
        all_dfs = []
        for code, name in self.indicators.items():
            records = self.fetch_indicator_data(code, start_year, end_year)
            if records:
                temp_df = pd.DataFrame([{"Country": r["country"]["value"], "Year": int(r["date"]), name: r["value"]}
                    for r in records if r["value"] is not None])
                if not temp_df.empty:
                    all_dfs.append(temp_df)

        if not all_dfs:
            return pd.DataFrame()

        final_df = all_dfs[0]
        for next_df in all_dfs[1:]:
            final_df = pd.merge(final_df, next_df, on = ["Country", "Year"], how = "outer")

        return final_df.reset_index(drop = True)
    
class Calculations:

    @staticmethod
    def _get_numeric_data(df):
        return df.select_dtypes(include='number').drop(columns=['Year'], errors='ignore')

    @staticmethod
    def calculate_stats(df):
        num_vars = Calculations._get_numeric_data(df)
        if num_vars.empty:
            return pd.DataFrame()

        return pd.DataFrame({
            'Mean': num_vars.mean(),
            'Std': num_vars.std(),
            'Min': num_vars.min(),
            'Max': num_vars.max(),
            'Median': num_vars.median()
        })

    @staticmethod
    def calculate_correlation_matrix(df):
        num_vars = Calculations._get_numeric_data(df)
        if num_vars.empty:
            return pd.DataFrame()
        return num_vars.corr(method='pearson')

    @staticmethod
    def perform_hellwig_math(data, X, var_type, weights):
        X = X.copy()
        for var, t in var_type.items():
            if t == "Destimulant":
                X[var] = -X[var]
        Z = (X - X.mean()) / X.std(ddof=0)
        pattern = Z.max()
        distances = np.sqrt(((Z - pattern) ** 2).mul(pd.Series(weights)).sum(axis=1))
        d0 = distances.mean() + 2 * distances.std(ddof=0)
        indicator = (1 - distances / d0).clip(lower=0)
        
        ranking = pd.DataFrame({"Country": data["Country"].values, "Indicator": indicator})
        ranking = ranking.sort_values("Indicator", ascending=False).reset_index(drop=True)
        ranking["Rank"] = ranking.index + 1
        return ranking

    @staticmethod
    def perform_k_means(df, n_clusters):
        num_vars = Calculations._get_numeric_data(df)
        numeric_cols = num_vars.columns.tolist()
        
        if num_vars.empty:
            return df, []
        
        X_scaled = StandardScaler().fit_transform(df[numeric_cols])
        clusters = KMeans(n_clusters=n_clusters, random_state=42, n_init=10).fit_predict(X_scaled)
        df_results = df.copy()
        df_results.insert(0, 'Cluster', clusters)
        return df_results, numeric_cols

class Visualizations:
    @staticmethod
    def create_map_fig(map_data, selected_indicator, selected_year, color_scale):
        fig = px.choropleth(
            map_data, locations='Country', locationmode='country names', 
            color=selected_indicator, hover_name='Country',
            color_continuous_scale=color_scale, 
            title=f"{selected_indicator} in European countries in {selected_year}"
        )
        fig.update_geos(center={"lat": 50, "lon": 10}, projection_scale=7, showcoastlines=True)
        fig.update_layout(margin={"r":0, "t":40, "l":0, "b":0}, width=900, height=450)
        return fig

    @staticmethod
    def create_heatmap_fig(corr_matrix, short_names):
        corr_matrix = corr_matrix.rename(columns=short_names, index=short_names)
        fig = px.imshow(corr_matrix, text_auto=".2f", color_continuous_scale="RdBu_r", aspect="auto")
        fig.update_layout(height=450, margin=dict(t=10, b=60, l=100, r=0), coloraxis_showscale=False)
        return fig


    @staticmethod
    def create_bar_10_altair(df_10, ascending=False):
        sort_order = 'x' if ascending else '-x'
        bar_color = "red" if ascending else "blue"

        fig = alt.Chart(df_10).mark_bar(color=bar_color).encode(
            x=alt.X('Indicator:Q', title='Indicator Value'),
            y=alt.Y('Country:N', title='Country', sort=sort_order)
        ).properties(
            height=400
        )
        return fig

    @staticmethod
    def create_radar_fig(df, features, short_names):
        df_norm = df.copy()
        df_norm[features] = (df_norm[features] - df_norm[features].min()) / (df_norm[features].max() - df_norm[features].min())
        cluster_profiles = df_norm.groupby('Cluster')[features].mean()
        
        fig = go.Figure()
        for cluster, values in cluster_profiles.iterrows():
            fig.add_trace(go.Scatterpolar(
                r=values, theta=[short_names.get(f, f) for f in features], 
                fill='toself', name=f'Cluster {cluster}'
            ))
        fig.update_layout(polar=dict(radialaxis=dict(range=[0, 1], visible=False)), showlegend=False)
        return fig

    @staticmethod
    def create_pca_fig(df, features):
        X_scaled = StandardScaler().fit_transform(df[features])
        components = PCA(n_components=2).fit_transform(X_scaled)
        pca_df = pd.DataFrame(components, columns=['PC1', 'PC2'])
        pca_df['Cluster'] = df['Cluster'].astype(str)
        pca_df['Label'] = df['Country'] if 'Country' in df else df.index
        
        fig = px.scatter(pca_df, x='PC1', y='PC2', color='Cluster', hover_name='Label')
        fig.update_layout(margin=dict(t=20, l=10, r=10))
        return fig

class AnalysisService:
    def __init__(self):
        self.calc = Calculations()
        self.viz = Visualizations()

    def calculate_stats(self, df):
        return self.calc.calculate_stats(df)

    def show_stats_table(self, stats_df):
        st.dataframe(stats_df.style.format("{:.2f}"))

    def generate_map_plot(self, df):
        if df.empty or 'Country' not in df.columns or 'Year' not in df.columns:
            st.error("No data available for analysis"); return

        indicator_cols = [col for col in df.columns if col not in ['Country', 'Year']]
        selected_indicator = st.selectbox("Select an indicator:", options=indicator_cols)
        available_years = sorted(df['Year'].unique())
        selected_year = st.selectbox("Select year:", available_years, index=len(available_years)-1)
        pastel_palettes = ["Blues", "Greens", "Oranges", "Purples", "Reds", "Teal"]
        color_scale = pastel_palettes[indicator_cols.index(selected_indicator) % len(pastel_palettes)]
        
        fig = self.viz.create_map_fig(df[df['Year'] == selected_year], selected_indicator, selected_year, color_scale)
        st.plotly_chart(fig, width = 'stretch')

    def generate_correlation_heatmap(self, df):
        corr_matrix = self.calc.calculate_correlation_matrix(df)
        if not corr_matrix.empty:
            fig = self.viz.create_heatmap_fig(corr_matrix, DataManager.get_short_names())
            st.plotly_chart(fig, width = 'stretch')

    def perform_hellwig(self, data, X, var_type, weights, year):
        ranking = self.calc.perform_hellwig_math(data, X, var_type, weights)
        st.markdown(f"<div class='custom-caption'>Table 3.1. Ranking of European countries based on the Hellwig method ({year})</div>", unsafe_allow_html=True)
        st.dataframe(ranking, width = 'stretch', hide_index=True)
        return ranking

    def generate_plot_best10(self, ranking):
        best10 = ranking.head(10)
        fig = self.viz.create_bar_10_altair(best10, ascending = False)
        st.altair_chart(fig, width = 'stretch')

    def generate_plot_worst10(self, ranking):
        worst10 = ranking.tail(10)
        fig = self.viz.create_bar_10_altair(worst10, ascending = True)
        st.altair_chart(fig, width = 'stretch')

    def perform_k_means(self, df, n_clusters):
        return self.calc.perform_k_means(df, n_clusters)

    def generate_radar_chart(self, df, features):
        fig = self.viz.create_radar_fig(df, features, DataManager.get_short_names())
        st.plotly_chart(fig, width = 'stretch')

    def generate_pca_scatter(self, df, features):
        fig = self.viz.create_pca_fig(df, features)
        st.plotly_chart(fig, width = 'stretch')
        
    def calculate_correlation_matrix(self, df):
        return self.calc.calculate_correlation_matrix(df)

    def generate_scatter_plot(self, df, x_var, y_var):
        latest_year = df["Year"].max()
        plot_data = df[df["Year"] == latest_year]
        fig = px.scatter(plot_data, x=x_var, y=y_var)
        fig.update_traces(marker=dict(size=9, opacity=0.75))
        st.plotly_chart(fig, width = 'stretch')

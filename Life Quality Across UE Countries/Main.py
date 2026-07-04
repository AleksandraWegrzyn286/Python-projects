import streamlit as st
import pandas as pd
import io
from Classes import DataManager, WorldBankService, AnalysisService
from Style import Style
import numpy as np

class MainApp:
    def __init__(self):
        self.dm = DataManager()
        self.api = WorldBankService()
        self.analysis = AnalysisService()

    def get_table_data(self):
        if "df" not in st.session_state:
            st.session_state["df"] = self.dm.load_default()
        return st.session_state["df"]

    def set_table_data(self, new_df):
        if new_df is not None and not new_df.empty:
            
            if 'Year' in new_df.columns:
                new_df['Year'] = pd.to_numeric(new_df['Year'], errors = 'coerce')
                new_df = new_df.dropna(subset=['Year']) 
                new_df['Year'] = new_df['Year'].astype(int)
            
            st.session_state["df"] = new_df

    def run_download_section(self, df):
        st.write("")
        Style.section_separator("Download dataset")

        df = df.copy()
        
        if not df.empty:
            col1, col2, col3 = st.columns([1, 1, 1], gap="small")

            with col1:
                csv_data = df.to_csv(index = False).encode("utf-8")
                st.download_button(label = "Download data as CSV file", data = csv_data, file_name = "exported_data.csv", mime = "text/csv", 
                                   width = "stretch")

            with col2:
                json_data = df.to_json(orient = "records", indent = 2)
                st.download_button(label = "Download data as a JSON file", data = json_data, file_name = "exported_data.json", mime = "application/json", 
                                   width = "stretch")

            with col3:
                buffer = io.BytesIO()
                with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
                    df.to_excel(writer, index = False, sheet_name = "Data")   
                st.download_button(label = "Download data as a XLSX file", data = buffer.getvalue(), file_name = "exported_data.xlsx",
                    mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width = "stretch")

    def run_tab1(self):
        Style.section_separator("Choose data source")
        action = st.radio("", ["Upload data file", "Fetch data from World Bank API"], horizontal = True)

        new_df = None 

        if action == "Upload data file":
            uploaded_file = st.file_uploader("Upload csv or xlsx file", type=["csv", "xlsx"])
            if uploaded_file:
                new_df = self.dm.load_uploaded(uploaded_file)
                new_df = DataManager.rename_columns(new_df)
                self.set_table_data(new_df)
                st.success("File loaded successfully")

        elif action == "Fetch data from World Bank API":
            
            if "start_year" not in st.session_state:
                st.session_state["start_year"] = 2015
            if "end_year" not in st.session_state:
                st.session_state["end_year"] = 2020

            with st.sidebar:
                st.markdown("""
                <div class="sidebar-header">
                    <div class="sidebar-title">Customize your analysis</div>
                    <div class="sidebar-subtitle">Set the scraped data range</div>
                </div>
                """, unsafe_allow_html = True)

                start_year = st.selectbox("Select start year:", list(range(2000, 2025)), index = list(range(2000, 2025)).index(st.session_state["start_year"]))
                end_year = st.selectbox("Select end year:", list(range(2000, 2025)), index = list(range(2000, 2025)).index(st.session_state["end_year"]))

            st.info("Data will be fetched using the World Bank API. Please select the desired start and end year in the sidebar to define the period for which the indicators will be retrieved")

            if start_year >= end_year:
                st.error("End year must be greater than start year")
                can_fetch = False
            else:
                can_fetch = True

            if can_fetch and st.button("Fetch data"):
                with st.spinner("Fetching data ..."):
        
                    st.session_state["df"] = pd.DataFrame()

                    raw_df = self.api.fetch_data(start_year, end_year)

                    if raw_df.empty:
                        st.warning("No data returned from API. Check the selected range or internet connection.")
                    else:
                        new_df = self.dm.clean_data(raw_df)
                        self.set_table_data(new_df)
                        st.session_state["start_year"] = start_year
                        st.session_state["end_year"] = end_year
                        st.success(f"Data from {start_year} to {end_year} fetched successfully")

        df = self.get_table_data()

        Style.section_separator("Dataset preview")
        if df.empty:
            st.info("No data available")
            return

        st.write("")
        rows_to_show = st.slider("Select number of rows to display:", min_value = 5, max_value = len(df), value = min(25, len(df)))
        st.dataframe(df.head(rows_to_show), width="stretch", hide_index=True)

        Style.section_separator("Data summary")
        col1, col2, col3 = st.columns(3)

        with col1:
            Style.style_metric("Total Records", len(df))

        with col2:
            countries = df['Country'].nunique() if 'Country' in df.columns else "N/A"
            Style.style_metric("Countries", countries)

        with col3:
            years_range = f"{int(df['Year'].min())} - {int(df['Year'].max())}" if 'Year' in df.columns else "N/A"
            Style.style_metric("Years", years_range)

        self.run_download_section(df)

    def run_tab2(self):

        df = DataManager.rename_columns(self.get_table_data())
        if df.empty:
            st.warning("No data available")
            return

        Style.section_separator("Descriptive statistics")
        st.write("")

        st.markdown("<div class='custom-caption'>Table 2.1. Statistical summary of indicators</div>", unsafe_allow_html = True)
        st.write("")
        
        stats = self.analysis.calculate_stats(df)
        self.analysis.show_stats_table(stats)

        st.divider()

        Style.section_separator("Geospacial visualization of indicators")
        st.write("")

        self.analysis.generate_map_plot(df)

        Style.section_separator("Correlation analysis")

        indicator_cols = [col for col in df.columns if col not in ['Country', 'Year']]
        if len(indicator_cols) < 2:
            st.warning("Not enough indicators (at least 2 required) for correlation analysis")
            return

        st.write("")
        col_selectors, col_metric = st.columns([1.2, 1])

        with col_selectors:
            st.write("")
            x_var = st.selectbox("Select indicator on x-axis:", indicator_cols)
            y_var = st.selectbox("Select indicator on y-axis:", indicator_cols, index = 1 if len(indicator_cols) > 1 else 0)

        corr_matrix = self.analysis.calculate_correlation_matrix(df)
        r_value = corr_matrix.loc[x_var, y_var] if x_var in corr_matrix.index and y_var in corr_matrix.columns else np.nan

        with col_metric:
            st.markdown("<h5 style='text-align: center;'>Pearson correlation coefficient</h5>", unsafe_allow_html = True)
            Style.style_metric("Strength of relationship", f"{r_value:.2f}")

        st.write("")
        col_scatter, col_heatmap = st.columns([1.0, 1.3])
        
        with col_scatter:
            st.markdown(f'<h6 style="text-align: center;">Relationship between {x_var} and {y_var}</h6>', unsafe_allow_html = True)
            self.analysis.generate_scatter_plot(df, x_var, y_var)

        with col_heatmap:
            st.markdown("<h6 style='text-align: center;'>Pearson correlation matrix</h6>", unsafe_allow_html = True)
            self.analysis.generate_correlation_heatmap(df)

    def run_tab3(self):
        df = DataManager.rename_columns(self.get_table_data())
        
        if df.empty:
            st.warning("No data available")
            return
    
        Style.section_separator("Year and variables selection")

        available_years = sorted(df["Year"].unique())
        selected_year = st.selectbox("Select analysis year:", available_years, index=len(available_years)-1, key="year_ordering")
        data = df[df["Year"] == selected_year].copy()

        numerical_df = (data.drop(columns=["Country", "Year"], errors="ignore").select_dtypes(include=np.number))
        all_numerical_vars = numerical_df.columns.tolist()
        selected_vars = st.multiselect("Select variables:", all_numerical_vars, default=all_numerical_vars)

        if not selected_vars:
            st.warning("No variables selected")
            return

        X = data[selected_vars].copy()

        Style.section_separator("Variables settings")

        var_type = {}
        weights = {}

        for var in selected_vars:
            st.markdown(f"**{var}**")
            col1, col2 = st.columns([1, 1])

            with col1:
                var_type[var] = st.selectbox("Type", ["Stimulant", "Destimulant"], key=f"type_{var}")

            with col2:
                weights[var] = st.number_input("Weight", min_value=0.0, value=1.0, step=0.1, key=f"weight_{var}")


        if sum(weights.values()) == 0:
            st.error("Sum of weights must be greater than zero")
            return

        Style.section_separator("Ranking")
        ranking = self.analysis.perform_hellwig(data, X, var_type, weights, selected_year)

        Style.section_separator("Best 10 European countries by quality of life")
        self.analysis.generate_plot_best10(ranking)

        Style.section_separator("Worst 10 European countries by quality of life")
        self.analysis.generate_plot_worst10(ranking)


    def run_tab4(self):
        df = DataManager.rename_columns(self.get_table_data())

        if df.empty:
            st.warning("No data available")
            return

        Style.section_separator("Cluster analysis")
        st.write("")
        
        available_years = sorted(df['Year'].unique())
        selected_year = st.selectbox("Select analysis year:", available_years, index=len(available_years) - 1, key="year_clustering")
        
        df = df[df['Year'] == selected_year].copy()       
        n_clusters = st.slider("Select number of clusters (k):", min_value = 2, max_value = 8, value = 3)
        
        df_clusters, features = self.analysis.perform_k_means(df, n_clusters)
        
        st.markdown("<div class='custom-caption'>Table 4.1. Results of k-means clustering</div>", unsafe_allow_html = True)
        st.write("")
        st.dataframe(df_clusters, width = "stretch", hide_index = True)
        
        st.divider()

        Style.section_separator("Visualisations of cluster profiles")
        st.write("")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown(f'<h6 style="text-align: center;">Radar chart</h6>', unsafe_allow_html = True)
            self.analysis.generate_radar_chart(df_clusters, features)
            
        with col2:
            st.markdown(f'<h6 style="text-align: center;">2-dimensional PCA scatter plot</h6>', unsafe_allow_html = True)
            self.analysis.generate_pca_scatter(df_clusters, features)

    def run(self):

        Style.title_centered()

        tab1, tab2, tab3, tab4 = st.tabs(["Overview", "Data Exploration", "Linear ordering", "K-means clustering"])  

        with tab1: 
            self.run_tab1()

        with tab2: 
            self.run_tab2()
        
        with tab3:
            self.run_tab3()

        with tab4: 
            self.run_tab4()

def main():
    Style.set_style()
    MainApp().run()

if __name__ == "__main__":
    main()
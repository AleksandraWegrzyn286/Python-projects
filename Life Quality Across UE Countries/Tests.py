import pytest
from unittest.mock import MagicMock
import pandas as pd
import numpy as np
from Classes import Calculations, Visualizations, AnalysisService, WorldBankService, DataManager
from Main import MainApp

class TestLifeQualityApp:

    @pytest.fixture
    def mock_api(self):
        api_mock = MagicMock(spec=WorldBankService)
        return api_mock

    @pytest.fixture
    def app(self, mock_api):
        application = MainApp()
        application.api = mock_api
        return application

    @pytest.fixture
    def sample_df(self):
        return pd.DataFrame({
            "Country": ["Poland", "Germany", "France"],
            "Year": [2020, 2020, 2020],
            "GDP per capita": [10000, 20000, 15000],
            "Population": [100, 200, 150],
            "Life expectancy": [78, 81, 80]
        })
    
    @pytest.fixture
    def calculations(self):
        return Calculations()

    def test_rename_columns(self, sample_df):
        df = pd.DataFrame({
            "SP.POP.TOTL": sample_df["Population"],
            "NY.GDP.PCAP.PP.KD": sample_df["GDP per capita"]
        })
        renamed = DataManager.rename_columns(df)
        assert "Population" in renamed.columns
        assert "GDP per capita" in renamed.columns
        assert "SP.POP.TOTL" not in renamed.columns

    def test_clean_data(self, sample_df):
        dm = DataManager()
        df = sample_df.copy()
        df.loc[0, "Country"] = "USA"
        cleaned = dm.clean_data(df)
        assert "USA" not in cleaned["Country"].values
        assert "France" in cleaned["Country"].values

    def test_fetch_data(self, app, mock_api):
        mock_api.fetch_data.return_value = pd.DataFrame({
            "Country": ["Poland", "Germany"],
            "Year": [2020, 2020],
            "GDP per capita": [10000, 20000]
        })
        df = app.api.fetch_data(2000, 2020)
        assert isinstance(df, pd.DataFrame)
        assert df.shape[0] == 2
        assert "GDP per capita" in df.columns
        mock_api.fetch_data.assert_called_once_with(2000, 2020)

    def test_set_table_data(self, app, sample_df):
        app.set_table_data(sample_df)
        df_in_state = app.get_table_data()
        assert df_in_state.equals(sample_df)

    def test_calculate_stats_values(self, calculations):
        df = pd.DataFrame({"Val": [10, 20, 30]})
        stats = calculations.calculate_stats(df)
        
        assert stats.loc["Val", "Mean"] == 20.0
        assert stats.loc["Val", "Median"] == 20.0
        assert stats.loc["Val", "Min"] == 10.0

    def test_hellwig_logic(self, calculations):
        data = pd.DataFrame({
            "Country": ["BestCountry", "WorstCountry"],
            "Var1": [100, 10]
        })
        X = data[["Var1"]]
        var_type = {"Var1": "Stimulant"}
        weights = {"Var1": 1.0}
        
        ranking = calculations.perform_hellwig_math(data, X, var_type, weights)
        
        assert ranking.loc[0, "Country"] == "BestCountry"
        assert ranking.loc[0, "Indicator"] > ranking.loc[1, "Indicator"]

    def test_k_means(self, calculations, sample_df):
        n_clusters = 2

        df_result, feat_cols = calculations.perform_k_means(sample_df, n_clusters)
        
        assert 'Cluster' in df_result.columns
        assert df_result.shape[0] == sample_df.shape[0]
        assert df_result['Cluster'].nunique() <= n_clusters
        assert all(col in df_result.columns for col in feat_cols)

    def test_correlation_matrix_empty_df(self, calculations):
        empty_df = pd.DataFrame()
        result = calculations.calculate_correlation_matrix(empty_df)
        assert isinstance(result, pd.DataFrame)
        assert result.empty
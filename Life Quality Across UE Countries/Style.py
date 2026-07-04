import streamlit as st

class Style:
    @staticmethod
    def set_style():
        st.set_page_config(layout = "wide")
        st.markdown(
            """
            <style>
            .stApp {
                background-color: #ffffff;
            }

            .custom-caption {
                font-size: 16px;      
                font-weight: 500;   
                color: #444444; 
            }

            div[data-testid="stTabs"] {
                width: 100%;
            }

            div[data-testid="stTabs"] button {
                width: 100%; 
                flex-grow: 1; 
                text-align: center; 
            }

            h1 {
                font-size: 35px;
            }
                
        .container { 
                justify-content: center; 
                align-items: center;
                align-text: center;  
                margin-bottom: 15px;
                display: flex;
            }
    
            .form-container {
                padding: 5px 40px;
                border-radius: 10px;
                background-color: #ffffff;
            }

            .table-container{
                display: flex; justify-content: center; align-items: center;
            }
            
            .table-content{
                max-height: 300px; overflow-y: auto; border-radius: 8px;
            }

            .sidebar .sidebar-content {
                background: #cccccc;
                padding: 1.5rem 1rem;
                border-right: 1px solid #e2e8f0;
            }
        
            .sidebar-header {
                text-align: center;
                margin-bottom: 1.5rem;
                padding-bottom: 1rem;
                border-bottom: 1px solid #e2e8f0;
            }
        
            .sidebar-title {
                font-size: 1.2rem;
                font-weight: 700;
                margin-bottom: 0.3rem;
                color: #FF4B4B;
            }
        
            .sidebar-subtitle {
                font-size: 0.85rem;
                color: #2d3748;
            }
            
            </style>
            """,
            unsafe_allow_html=True
        )

    @staticmethod
    def title_centered():
        st.markdown("""
            <h1 style="text-align:center;">
                Data Analysis: <b><code>Quality of Life</code></b> in European Countries
            </h1>
            <div style="height:30px;"></div>
        """, unsafe_allow_html=True)
        st.write("")
    
    @staticmethod
    def style_metric(label, value):
        st.markdown(f"""
        <div style="
            background-color:#fff;
            border:1px solid #E0E0E0;
            border-radius:10px;
            padding:15px;
            text-align:center;
            margin-bottom:10px;
            width:100%;
            box-shadow:2px 2px 8px rgba(0,0,0,0.1);
        ">
            <div style="font-size:1.1rem;color:#2d3748;font-weight:400">{label}</div>
            <div style="font-size:2.5rem;font-weight:500;color:#FF4B4B;margin-top:-9px">{value}</div>
        </div>
        """, unsafe_allow_html=True)

    @staticmethod
    def section_separator(text):
        st.write("")
        st.subheader(text)
        st.markdown("<hr style='margin-top:0;margin-bottom:1rem;border-top:1px solid #ddd;'>", unsafe_allow_html=True)
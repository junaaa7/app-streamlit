import streamlit as st
import pandas as pd
import numpy as np
import re
from datetime import datetime

st.set_page_config(
    page_title="SPK Pemilihan Laptop",
    page_icon="https://streamlit.io/images/brand/streamlit-mark-color.png",
    layout="wide"
)

class SAWMethod:
    def __init__(self):
        self.criteria = {
            'Price_euros': {'weight': 0.25, 'type': 'cost'},
            'processor_score': {'weight': 0.20, 'type': 'benefit'},
            'Ram': {'weight': 0.15, 'type': 'benefit'},
            'storage_score': {'weight': 0.15, 'type': 'benefit'},
            'Inches': {'weight': 0.10, 'type': 'benefit'},
            'gpu_score': {'weight': 0.10, 'type': 'benefit'},
            'weight_score': {'weight': 0.05, 'type': 'benefit'}
        }
    
    def normalize_matrix(self, data):
        """Normalisasi matriks keputusan"""
        normalized = data.copy()
        
        for criterion, props in self.criteria.items():
            if criterion in data.columns:
                if props['type'] == 'benefit':
                    max_val = data[criterion].max()
                    if max_val > 0:
                        normalized[criterion] = data[criterion] / max_val
                    else:
                        normalized[criterion] = 0
                else:  # cost
                    min_val = data[criterion].min()
                    if min_val > 0:
                        normalized[criterion] = min_val / data[criterion]
                    else:
                        normalized[criterion] = 0
        
        return normalized
    
    def calculate_score(self, normalized_data):
        """Menghitung skor akhir"""
        scores = []
        
        for idx, row in normalized_data.iterrows():
            score = 0
            for criterion, props in self.criteria.items():
                if criterion in normalized_data.columns:
                    score += row[criterion] * props['weight']
            scores.append(score)
        
        return scores
    
    def rank_laptops(self, data):
        """Ranking laptop berdasarkan skor SAW"""
        normalized_data = self.normalize_matrix(data)
        scores = self.calculate_score(normalized_data)
        
        result = data.copy()
        result['Skor'] = scores
        result['Ranking'] = result['Skor'].rank(ascending=False)
        result = result.sort_values('Ranking')
        
        return result

class DataProcessor:
    @staticmethod
    def extract_ram_gb(ram_str):
        """Ekstrak nilai RAM dalam GB"""
        if pd.isna(ram_str):
            return 4
        ram_str = str(ram_str).upper()
        if 'GB' in ram_str:
            return int(re.findall(r'(\d+)GB', ram_str)[0])
        elif 'TB' in ram_str:
            return int(re.findall(r'(\d+)TB', ram_str)[0]) * 1024
        else:
            return 4
    
    @staticmethod
    def extract_storage_size(memory_str):
        """Ekstrak total storage size dalam GB"""
        if pd.isna(memory_str):
            return 256
        
        memory_str = str(memory_str).upper()
        total_gb = 0
        
        # Extract SSD
        ssd_matches = re.findall(r'(\d+)GB\s*SSD|(\d+)GB\s*Flash\s*Storage', memory_str)
        for match in ssd_matches:
            for group in match:
                if group:
                    total_gb += int(group)
        
        # Extract HDD
        hdd_matches = re.findall(r'(\d+)TB\s*HDD|(\d+)GB\s*HDD', memory_str)
        for match in hdd_matches:
            for group in match:
                if group:
                    if 'TB' in memory_str:
                        total_gb += int(group) * 1024
                    else:
                        total_gb += int(group)
        
        # Fallback untuk nilai yang tidak terdeteksi
        if total_gb == 0:
            if '256' in memory_str:
                total_gb = 256
            elif '512' in memory_str:
                total_gb = 512
            elif '128' in memory_str:
                total_gb = 128
            elif '1TB' in memory_str:
                total_gb = 1024
            else:
                total_gb = 256
        
        return total_gb
    
    @staticmethod
    def extract_cpu_score(cpu_str):
        """Beri skor processor berdasarkan tipe dan kecepatan"""
        if pd.isna(cpu_str):
            return 5
        
        cpu_str = str(cpu_str).upper()
        score = 5
        
        # Deteksi tipe processor
        if 'I9' in cpu_str or 'RYZEN 9' in cpu_str:
            score += 4
        elif 'I7' in cpu_str or 'RYZEN 7' in cpu_str:
            score += 3
        elif 'I5' in cpu_str or 'RYZEN 5' in cpu_str:
            score += 2
        elif 'I3' in cpu_str:
            score += 1
        elif 'M3' in cpu_str or 'CORE M' in cpu_str:
            score += 0
        else:
            score -= 1
        
        # Deteksi kecepatan
        ghz_matches = re.findall(r'(\d+\.\d+)GHZ', cpu_str)
        if ghz_matches:
            speed = float(ghz_matches[0])
            if speed >= 3.0:
                score += 2
            elif speed >= 2.5:
                score += 1
            elif speed < 1.5:
                score -= 1
        
        return max(1, min(10, score))
    
    @staticmethod
    def extract_gpu_score(gpu_str):
        """Beri skor GPU berdasarkan tipe"""
        if pd.isna(gpu_str):
            return 5
        
        gpu_str = str(gpu_str).upper()
        
        if 'RTX' in gpu_str or 'GTX 1080' in gpu_str or 'GTX 1070' in gpu_str:
            return 10
        elif 'GTX 1060' in gpu_str or 'GTX 1050' in gpu_str:
            return 8
        elif 'MX150' in gpu_str or 'RX 560' in gpu_str:
            return 7
        elif '940MX' in gpu_str or 'RADEON R7' in gpu_str:
            return 6
        elif 'HD GRAPHICS' in gpu_str or 'INTEL HD' in gpu_str or 'IRIS' in gpu_str:
            return 5
        elif 'RADEON R5' in gpu_str:
            return 4
        elif 'RADEON R4' in gpu_str or 'RADEON R2' in gpu_str:
            return 3
        else:
            return 5
    
    @staticmethod
    def extract_weight_kg(weight_str):
        """Ekstrak berat dalam kg"""
        if pd.isna(weight_str):
            return 2.0
        
        weight_str = str(weight_str)
        kg_match = re.findall(r'(\d+\.?\d*)KG', weight_str.upper())
        if kg_match:
            return float(kg_match[0])
        else:
            # Jika format tidak sesuai, return nilai default
            return 2.0
    
    @staticmethod
    def process_data(df):
        """Process raw dataset untuk analisis SAW"""
        processed_df = df.copy()
        
        # Ekstrak dan transformasi data
        processed_df['Ram'] = processed_df['Ram'].apply(DataProcessor.extract_ram_gb)
        processed_df['storage_score'] = processed_df['Memory'].apply(DataProcessor.extract_storage_size)
        processed_df['processor_score'] = processed_df['Cpu'].apply(DataProcessor.extract_cpu_score)
        processed_df['gpu_score'] = processed_df['Gpu'].apply(DataProcessor.extract_gpu_score)
        processed_df['weight_score'] = processed_df['Weight'].apply(DataProcessor.extract_weight_kg)
        
        # Konversi harga ke Rupiah (asumsi 1 euro = 17000 IDR)
        processed_df['Price_rupiah'] = processed_df['Price_euros'] * 17000
        
        # Normalisasi weight score (semakin ringan semakin baik)
        processed_df['weight_score'] = 10 - (processed_df['weight_score'] / 0.5)
        processed_df['weight_score'] = processed_df['weight_score'].clip(1, 10)
        
        return processed_df

def main():
    st.title("💻 Sistem Pendukung Keputusan Pemilihan Laptop")
    st.markdown("### Metode Simple Additive Weighting (SAW)")
    
    # Sidebar untuk input bobot kriteria
    st.sidebar.header("⚖️ Bobot Kriteria")
    
    # Inisialisasi metode SAW
    saw = SAWMethod()
    
    # Input bobot manual
    st.sidebar.subheader("Atur Bobot Kriteria")
    total_weight = 0
    
    for criterion, props in saw.criteria.items():
        weight = st.sidebar.slider(
            f"Bobot {criterion.replace('_', ' ').title()}",
            min_value=0.0,
            max_value=1.0,
            value=props['weight'],
            step=0.05,
            help=f"Tipe: {props['type']}"
        )
        saw.criteria[criterion]['weight'] = weight
        total_weight += weight
    
    # Validasi total bobot
    if abs(total_weight - 1.0) > 0.01:
        st.sidebar.warning(f"Total bobot: {total_weight:.2f}. Harus sama dengan 1.0")
    
    # Main content
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["📊 Data Laptop", "🔄 Data Processing", "⚡ Perhitungan", "🏆 Hasil Ranking", "📈 Rekomendasi"])
    
    # Load data
    @st.cache_data
    def load_data():
        try:
            df = pd.read_csv('laptop_price.csv')
            processor = DataProcessor()
            return processor.process_data(df)
        except:
            st.error("File laptop_price.csv tidak ditemukan. Pastikan file berada di direktori yang sama.")
            return pd.DataFrame()
    
    df = load_data()
    
    # Tab 1: Data Laptop
    with tab1:
        st.header("Data Laptop Original")
        
        if not df.empty:
            st.success(f"Dataset berhasil dimuat! Total {len(df)} laptop")
            
            # Tampilkan data original
            st.subheader("Data Original (Sample 20 data)")
            display_cols = ['Company', 'Product', 'TypeName', 'Inches', 'ScreenResolution', 
                          'Cpu', 'Ram', 'Memory', 'Gpu', 'OpSys', 'Weight', 'Price_euros']
            st.dataframe(df[display_cols].head(20), use_container_width=True)
            
            # Statistik data
            st.subheader("Statistik Data")
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Jumlah Laptop", len(df))
            with col2:
                st.metric("Harga Rata-rata", f"€{df['Price_euros'].mean():.2f}")
            with col3:
                st.metric("RAM Rata-rata", f"{df['Ram'].mean():.1f} GB")
            with col4:
                st.metric("Ukuran Layar Rata-rata", f"{df['Inches'].mean():.1f}\"")
            
            # Filter data
            st.subheader("Filter Data")
            col1, col2, col3 = st.columns(3)
            
            with col1:
                companies = st.multiselect("Pilih Perusahaan", df['Company'].unique(), default=df['Company'].unique())
            with col2:
                min_price, max_price = st.slider(
                    "Rentang Harga (€)",
                    min_value=int(df['Price_euros'].min()),
                    max_value=int(df['Price_euros'].max()),
                    value=(int(df['Price_euros'].min()), int(df['Price_euros'].max()))
                )
            with col3:
                min_ram, max_ram = st.slider(
                    "Rentang RAM (GB)",
                    min_value=int(df['Ram'].min()),
                    max_value=int(df['Ram'].max()),
                    value=(int(df['Ram'].min()), int(df['Ram'].max()))
                )
            
            filtered_df = df[
                (df['Company'].isin(companies)) &
                (df['Price_euros'] >= min_price) &
                (df['Price_euros'] <= max_price) &
                (df['Ram'] >= min_ram) &
                (df['Ram'] <= max_ram)
            ]
            
            st.metric("Jumlah Laptop setelah Filter", len(filtered_df))
    
    # Tab 2: Data Processing
    with tab2:
        st.header("Data Processing untuk SAW")
        
        if not df.empty:
            st.subheader("Data yang Sudah Diproses")
            
            # Tampilkan data processed
            processed_cols = ['Company', 'Product', 'Price_euros', 'Ram', 'storage_score', 
                           'processor_score', 'gpu_score', 'Inches', 'weight_score']
            st.dataframe(df[processed_cols].head(20), use_container_width=True)
            
            # Deskripsi fitur yang diproses
            st.subheader("Deskripsi Fitur yang Diproses")
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("**Price_euros**: Harga laptop dalam Euro")
                st.write("**Ram**: Kapasitas RAM dalam GB")
                st.write("**storage_score**: Total storage dalam GB")
                st.write("**processor_score**: Skor processor (1-10)")
                
            with col2:
                st.write("**gpu_score**: Skor GPU (1-10)")
                st.write("**Inches**: Ukuran layar dalam inci")
                st.write("**weight_score**: Skor berat (semakin ringan semakin tinggi)")
            
            # Distribusi fitur
            st.subheader("Distribusi Fitur")
            feature = st.selectbox("Pilih fitur untuk dilihat distribusinya:", 
                                ['Price_euros', 'Ram', 'storage_score', 'processor_score', 'gpu_score'])
            
            if feature:
                st.bar_chart(df[feature].value_counts().sort_index())
    
    # Tab 3: Perhitungan
    with tab3:
        st.header("Proses Perhitungan SAW")
        
        if not df.empty:
            # Data untuk perhitungan SAW
            saw_data = df[['Price_euros', 'processor_score', 'Ram', 'storage_score', 
                         'Inches', 'gpu_score', 'weight_score']].copy()
            
            # Matriks keputusan
            st.subheader("Matriks Keputusan (Sample 15 data)")
            st.dataframe(saw_data.head(15), use_container_width=True)
            
            # Normalisasi matriks
            st.subheader("Matriks Ternormalisasi (Sample 15 data)")
            normalized_matrix = saw.normalize_matrix(saw_data)
            st.dataframe(normalized_matrix.head(15), use_container_width=True)
            
            # Bobot kriteria
            st.subheader("Bobot Kriteria")
            weights_df = pd.DataFrame([
                {'Kriteria': crit.replace('_', ' ').title(), 
                 'Bobot': props['weight'], 
                 'Tipe': props['type']}
                for crit, props in saw.criteria.items()
            ])
            st.dataframe(weights_df, use_container_width=True)
    
    # Tab 4: Hasil Ranking
    with tab4:
        st.header("Hasil Ranking Laptop")
        
        if not df.empty:
            # Hitung ranking
            saw_data = df[['Price_euros', 'processor_score', 'Ram', 'storage_score', 
                         'Inches', 'gpu_score', 'weight_score']].copy()
            result = saw.rank_laptops(saw_data)
            
            # Gabungkan dengan data original
            final_result = df[['Company', 'Product', 'TypeName', 'Inches', 'Ram', 
                            'Memory', 'Cpu', 'Gpu', 'Weight', 'Price_euros', 'Price_rupiah']].copy()
            final_result['Skor'] = result['Skor']
            final_result['Ranking'] = result['Ranking']
            final_result = final_result.sort_values('Ranking')
            
            # Tampilkan hasil
            st.subheader("Tabel Ranking Laptop")
            st.dataframe(final_result, use_container_width=True)
            
            # Download hasil
            csv = final_result.to_csv(index=False)
            st.download_button(
                label="📥 Download Hasil Ranking (CSV)",
                data=csv,
                file_name="ranking_laptop.csv",
                mime="text/csv"
            )
            
            # Visualisasi skor
            st.subheader("Visualisasi Skor Top 20 Laptop")
            top_20 = final_result.head(20)
            chart_data = top_20[['Product', 'Skor']].set_index('Product')
            st.bar_chart(chart_data)
    
    # Tab 5: Rekomendasi
    with tab5:
        st.header("Rekomendasi Laptop Terbaik")
        
        if not df.empty and 'final_result' in locals():
            # Ambil 5 terbaik
            top_5 = final_result.head(5)
            
            st.success("🎉 Berikut 5 rekomendasi laptop terbaik berdasarkan preferensi Anda:")
            
            # Tampilkan rekomendasi
            for idx, (_, laptop) in enumerate(top_5.iterrows(), 1):
                with st.container():
                    st.markdown(f"### 🏅 Peringkat {idx}: {laptop['Company']} {laptop['Product']}")
                    
                    col1, col2, col3 = st.columns([2, 1, 1])
                    
                    with col1:
                        st.write(f"**Tipe:** {laptop['TypeName']}")
                        st.write(f"**Processor:** {laptop['Cpu']}")
                        st.write(f"**GPU:** {laptop['Gpu']}")
                        st.write(f"**Memory:** {laptop['Memory']}")
                        
                    with col2:
                        st.write(f"**Layar:** {laptop['Inches']}\"")
                        st.write(f"**RAM:** {laptop['Ram']}GB")
                        st.write(f"**Berat:** {laptop['Weight']}")
                        
                    with col3:
                        st.metric("Skor", f"{laptop['Skor']:.4f}")
                        st.metric("Harga", f"€{laptop['Price_euros']:.2f}")
                        st.metric("Rp", f"Rp {laptop['Price_rupiah']:,.0f}")
                    
                    st.progress(float(laptop['Skor']))
                    st.markdown("---")
            
            # Rekomendasi berdasarkan budget
            st.subheader("🔍 Rekomendasi Berdasarkan Budget")
            
            col1, col2 = st.columns(2)
            
            with col1:
                budget_currency = st.radio("Mata uang budget:", ["Euro (€)", "Rupiah (Rp)"])
                
            with col2:
                if budget_currency == "Euro (€)":
                    budget = st.slider(
                        "Budget Anda (€)",
                        min_value=int(df['Price_euros'].min()),
                        max_value=int(df['Price_euros'].max()),
                        value=1000,
                        step=50
                    )
                    budget_rp = budget * 17000
                else:
                    budget_rp = st.slider(
                        "Budget Anda (Rp)",
                        min_value=int(df['Price_rupiah'].min()),
                        max_value=int(df['Price_rupiah'].max()),
                        value=17000000,
                        step=1000000
                    )
                    budget = budget_rp / 17000
            
            affordable_laptops = final_result[final_result['Price_euros'] <= budget]
            
            if not affordable_laptops.empty:
                best_affordable = affordable_laptops.iloc[0]
                st.success(f"**Rekomendasi terbaik untuk budget {budget_currency.split(' ')[0]} {budget:,.0f}:**")
                
                col1, col2, col3 = st.columns([2, 1, 1])
                with col1:
                    st.info(f"**{best_affordable['Company']} {best_affordable['Product']}**")
                    st.write(f"Skor: {best_affordable['Skor']:.4f} | Ranking: #{int(best_affordable['Ranking'])}")
                with col2:
                    st.metric("Harga", f"€{best_affordable['Price_euros']:.2f}")
                with col3:
                    st.metric("Rp", f"Rp {best_affordable['Price_rupiah']:,.0f}")
            else:
                st.warning("Tidak ada laptop yang sesuai dengan budget ini. Coba tingkatkan budget Anda.")

    # Footer
    st.markdown("---")
    st.markdown(
        "**Sistem Pendukung Keputusan Pemilihan Laptop** | "
        "Metode SAW | Dataset: Laptop Prices | © 2025"
    )

if __name__ == "__main__":
    main()
import streamlit as st
import pandas as pd
import io
from nlp_processor import check_text, format_matches

st.set_page_config(page_title="Grammar & Alignment Checker", layout="wide")

st.title("🌐 Grammar & Spelling Checker for Spreadsheets")
st.markdown("Upload an Excel file, select your language, and let the tool find and fix errors.")

# Comprehensive list of languages supported by LanguageTool
SUPPORTED_LANGUAGES = {
    "French": "fr",
    "English (US)": "en-US",
    "English (UK)": "en-GB",
    "English (AU)": "en-AU",
    "English (CA)": "en-CA",
    "Spanish": "es",
    "German": "de",
    "German (AT)": "de-AT",
    "German (CH)": "de-CH",
    "Italian": "it",
    "Portuguese (PT)": "pt-PT",
    "Portuguese (BR)": "pt-BR",
    "Dutch": "nl",
    "Danish": "da",
    "Swedish": "sv",
    "Russian": "ru",
    "Polish": "pl",
    "Chinese": "zh-CN",
    "Japanese": "ja-JP",
    "Arabic": "ar",
    "Greek": "el",
    "Esperanto": "eo"
}

# Sidebar for controls
with st.sidebar:
    st.header("Settings")
    selected_lang_name = st.selectbox("Select Language", list(SUPPORTED_LANGUAGES.keys()))
    lang_code = SUPPORTED_LANGUAGES[selected_lang_name]
    
    uploaded_file = st.file_uploader("Upload Excel File", type=["xlsx"])

if uploaded_file is not None:
    # Read the excel file
    try:
        df = pd.read_excel(uploaded_file)
        st.success("File uploaded successfully!")
    except Exception as e:
        st.error(f"Error reading file: {e}")
        st.stop()

    # Column selection
    st.subheader("1. Select columns to check")
    text_columns = df.select_dtypes(include=['object', 'string']).columns.tolist()
    
    if not text_columns:
        st.warning("No text columns found in the uploaded file.")
        st.stop()
        
    selected_cols = st.multiselect("Columns to analyze", text_columns, default=text_columns)

    if st.button("Analyze Selected Columns", type="primary"):
        if not selected_cols:
            st.warning("Please select at least one column.")
        else:
            # Calculate total cells to process
            total_rows = len(df)
            total_cells = len(selected_cols) * total_rows
            
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            with st.spinner(f"Analyzing text for {selected_lang_name} grammar and spelling..."):
                # Create a copy to store corrections
                corrected_df = df.copy()
                
                # To store detailed error reports
                report_data = []
                
                processed_count = 0

                for col in selected_cols:
                    for idx, row in df.iterrows():
                        processed_count += 1
                        
                        # Update progress
                        percent_complete = int((processed_count / total_cells) * 100)
                        progress_bar.progress(percent_complete)
                        status_text.text(f"Processing: Column '{col}', Row {idx+1} of {total_rows} ({processed_count}/{total_cells} total cells)")

                        text = row[col]
                        
                        if pd.isna(text) or not str(text).strip():
                            continue
                            
                        # Check text
                        matches, corrected_text = check_text(str(text), lang_code)
                        
                        if matches:
                            # Update the corrected dataframe
                            corrected_df.at[idx, col] = corrected_text
                            
                            # Add to report
                            report_data.append({
                                "Row": idx + 1, # Changed from idx + 2 to idx + 1 per user request
                                "Column": col,
                                "Original": str(text),
                                "Errors Found": len(matches),
                                "Details": format_matches(matches),
                                "Suggested Correction": corrected_text
                            })
                
                st.session_state['corrected_df'] = corrected_df
                st.session_state['report_data'] = report_data
                
                # Clear progress indicators
                progress_bar.empty()
                status_text.empty()
                
                st.success("Analysis complete!")

    # Display results if available in session state
    if 'corrected_df' in st.session_state:
        st.subheader("2. Review Corrections")
        st.markdown("The table below shows the data with **auto-applied corrections**. You can manually edit the cells if needed.")
        
        # Display data editor
        edited_df = st.data_editor(st.session_state['corrected_df'], num_rows="dynamic", use_container_width=True)
        
        # Display detailed report in an expander
        if st.session_state['report_data']:
            with st.expander("View Detailed Error Report"):
                st.dataframe(pd.DataFrame(st.session_state['report_data']), use_container_width=True)
        else:
            st.info("No errors were found in the selected columns!")

        # Download button
        st.subheader("3. Export Results")
        
        # Prepare dynamic filename
        orig_filename = uploaded_file.name
        if "." in orig_filename:
            base_name = ".".join(orig_filename.split(".")[:-1])
            ext = orig_filename.split(".")[-1]
            new_filename = f"{base_name}_AI_Corrected.{ext}"
        else:
            new_filename = f"{orig_filename}_AI_Corrected.xlsx"

        # To preserve formatting and hyperlinks, we load the original workbook with openpyxl
        # and only update the cells that were edited in the data_editor
        output = io.BytesIO()
        
        try:
            import openpyxl
            # Reload original workbook to keep styles/links
            uploaded_file.seek(0)
            wb = openpyxl.load_workbook(uploaded_file)
            ws = wb.active # Assuming the first sheet
            
            # Find column indices for the dataframe columns
            # Excel columns are 1-indexed
            header_row = [cell.value for cell in ws[1]]
            
            # Iterate through edited_df and apply changes to openpyxl sheet
            for col_name in edited_df.columns:
                if col_name in header_row:
                    col_idx = header_row.index(col_name) + 1
                    for row_idx, value in enumerate(edited_df[col_name]):
                        # Update the cell value. Openpyxl preserves the hyperlink 
                        # if we don't overwrite the whole cell object.
                        current_cell = ws.cell(row=row_idx + 2, column=col_idx)
                        if current_cell.value != value:
                            current_cell.value = value
            
            wb.save(output)
        except Exception as e:
            st.warning(f"Note: Could not preserve original formatting perfectly. Falling back to standard export. Error: {e}")
            output = io.BytesIO()
            edited_df.to_excel(output, index=False, engine='openpyxl')
        
        excel_data = output.getvalue()
        
        st.download_button(
            label="Download Corrected Excel",
            data=excel_data,
            file_name=new_filename,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary"
        )
else:
    st.info("Please upload an Excel file from the sidebar to begin.")

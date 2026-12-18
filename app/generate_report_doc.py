"""
Script to generate a formatted Microsoft Word (.docx) document 
containing the extensive technical documentation and research report 
for the SONICS Dataset Preparation & Perturbation Studio.
"""

import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn


def set_cell_background(cell, hex_color):
    """Set background shading for a table cell."""
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Set inner padding for table cell."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)


def add_code_block(doc, code_str):
    """Adds a stylized code block with monospace font and gray background."""
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    
    cell = table.cell(0, 0)
    cell.width = Inches(6.5)
    set_cell_background(cell, "F1F5F9")
    set_cell_margins(cell, top=120, bottom=120, left=180, right=180)
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    
    run = p.add_run(code_str)
    run.font.name = "Consolas"
    run.font.size = Pt(9.5)
    run.font.color.rgb = RGBColor(30, 41, 59)
    doc.add_paragraph()  # spacing after table


def add_callout(doc, quote_text, bold_prefix=""):
    """Adds an academic callout box with a colored left border and light shading."""
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    
    cell = table.cell(0, 0)
    cell.width = Inches(6.5)
    set_cell_background(cell, "F8FAFC")
    set_cell_margins(cell, top=140, bottom=140, left=200, right=180)
    
    # Left border
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="2563EB"/>'
        f'<w:top w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'<w:bottom w:val="none"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(borders)
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.2
    
    if bold_prefix:
        r_pre = p.add_run(bold_prefix + " ")
        r_pre.bold = True
        r_pre.font.name = "Segoe UI"
        r_pre.font.size = Pt(10)
        r_pre.font.color.rgb = RGBColor(37, 99, 235)
        
    r_body = p.add_run(quote_text)
    r_body.italic = True
    r_body.font.name = "Segoe UI"
    r_body.font.size = Pt(10)
    r_body.font.color.rgb = RGBColor(51, 65, 85)
    doc.add_paragraph()


def generate_documentation_docx(filename="SONICS_Dataset_Preparation_Studio_Report.docx"):
    doc = docx.Document()

    # Set standard 1-inch margins
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    # Document Title
    title_p = doc.add_paragraph()
    title_p.paragraph_format.space_before = Pt(0)
    title_p.paragraph_format.space_after = Pt(4)
    run_title = title_p.add_run("SONICS Dataset Preparation & Perturbation Studio")
    run_title.bold = True
    run_title.font.name = "Segoe UI"
    run_title.font.size = Pt(22)
    run_title.font.color.rgb = RGBColor(15, 23, 42)

    # Subtitle
    sub_p = doc.add_paragraph()
    sub_p.paragraph_format.space_before = Pt(0)
    sub_p.paragraph_format.space_after = Pt(18)
    run_sub = sub_p.add_run("Research Technical Documentation, System Architecture, & Experimental Specification")
    run_sub.font.name = "Segoe UI"
    run_sub.font.size = Pt(12)
    run_sub.font.color.rgb = RGBColor(100, 116, 139)

    # Horizontal divider
    p_div = doc.add_paragraph()
    p_div.paragraph_format.space_after = Pt(12)
    r_div = p_div.add_run("―" * 48)
    r_div.font.color.rgb = RGBColor(203, 213, 225)

    # Helper function for headings
    def add_sec_heading(title, level=1):
        h = doc.add_heading(title, level=level)
        h.paragraph_format.keep_with_next = True
        run = h.runs[0]
        run.font.name = "Segoe UI"
        if level == 1:
            h.paragraph_format.space_before = Pt(16)
            h.paragraph_format.space_after = Pt(6)
            run.font.size = Pt(15)
            run.font.color.rgb = RGBColor(30, 41, 59)
            run.bold = True
        elif level == 2:
            h.paragraph_format.space_before = Pt(12)
            h.paragraph_format.space_after = Pt(4)
            run.font.size = Pt(12.5)
            run.font.color.rgb = RGBColor(51, 65, 85)
            run.bold = True
        return h

    def add_body_paragraph(text, space_after=6):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(text)
        r.font.name = "Segoe UI"
        r.font.size = Pt(10.5)
        r.font.color.rgb = RGBColor(51, 65, 85)
        return p

    # --- SECTION 1 ---
    add_sec_heading("1. System Overview & Research Purpose", level=1)
    
    add_sec_heading("1.1 Context & Motivation", level=2)
    add_body_paragraph(
        "Modern research in synthetic audio detection and AI-generated music classification (such as identifying "
        "tracks synthesized by generative platforms like Suno and Udio) requires robust evaluation of deep neural "
        "network models under realistic transmission channels and acoustic degradations. The SONICS benchmark provides "
        "a comprehensive corpus containing thousands of authentic songs alongside synthetic equivalents with rich metadata. "
        "However, classifiers trained exclusively on pristine audio often exhibit vulnerability to common real-world "
        "distribution shifts, including lossy compression, frequency bandwidth limitations, resampling, and tempo/pitch alterations."
    )

    add_sec_heading("1.2 Tool Purpose", level=2)
    add_body_paragraph(
        "The SONICS Dataset Preparation & Perturbation Studio was designed and engineered as a desktop-native, "
        "non-destructive data curation system. Its primary research functions include:"
    )
    
    bullet_items = [
        ("Ratio-Controlled Subsampling: ", "Extract arbitrary, researcher-defined proportions of genuine (real) versus synthetic (fake) audio tracks from the full SONICS repository."),
        ("Deterministic Reproducibility: ", "Guarantee that identical experimental cohorts are extracted across differing computing environments via seed-pinned pseudorandom sampling."),
        ("Controlled Acoustic Perturbations: ", "Apply standardized acoustic transformations (resampling up to 48 kHz, phase vocoder pitch/tempo adjustments, Butterworth low-pass filtering, ITU-R BS.1770-4 loudness normalization, and lossy psychoacoustic compression) to benchmark model generalization."),
        ("Metadata Manifest Parity: ", "Simultaneously generate filtered metadata CSV files (real_songs.csv and fake_songs.csv) preserving complete annotation columns for the selected subset."),
        ("Non-Destructive Integrity: ", "Ensure read-only protection of source dataset files and validate destination directories to prevent data corruption or file collisions.")
    ]
    for b_title, b_desc in bullet_items:
        bp = doc.add_paragraph(style='List Bullet')
        bp.paragraph_format.space_before = Pt(0)
        bp.paragraph_format.space_after = Pt(3)
        bp.paragraph_format.line_spacing = 1.15
        r1 = bp.add_run(b_title)
        r1.bold = True
        r1.font.name = "Segoe UI"
        r1.font.size = Pt(10.5)
        r1.font.color.rgb = RGBColor(30, 41, 59)
        r2 = bp.add_run(b_desc)
        r2.font.name = "Segoe UI"
        r2.font.size = Pt(10.5)
        r2.font.color.rgb = RGBColor(71, 85, 105)

    # --- SECTION 2 ---
    add_sec_heading("2. System Architecture & Modular Design", level=1)
    add_body_paragraph(
        "The application is structured into decoupled modules separating presentation, file system orchestration, "
        "multithreaded job execution, and digital signal processing algorithms:"
    )

    arch_diagram = (
        "+-------------------------------------------------------------------------+\n"
        "|                        User Interface (PySide6)                         |\n"
        "|   [1. Initialize] -> [2. Perturbation] -> [3. Processing] -> [4. Done]   |\n"
        "+------------------------------------+------------------------------------+\n"
        "                                     | Submits configurations\n"
        "                                     v\n"
        "+-------------------------------------------------------------------------+\n"
        "|                   Dataset Manager (dataset_manager.py)                  |\n"
        "|  * Directory validation & integrity verification                        |\n"
        "|  * Whole-number ratio factorization & batch scaling                     |\n"
        "|  * Seeded pseudorandom sampling (PRNG)                                  |\n"
        "|  * Manifest CSV subset extraction & generation                          |\n"
        "+------------------------------------+------------------------------------+\n"
        "                                     | Submits work queue\n"
        "                                     v\n"
        "+-------------------------------------------------------------------------+\n"
        "|                 Worker Thread (worker_thread.py - QThread)              |\n"
        "|  * Asynchronous non-blocking background queue                           |\n"
        "|  * Real-time ETA computation based on sample throughput                 |\n"
        "|  * Signal/Slot progress emission & atomic cancellation                  |\n"
        "+------------------------------------+------------------------------------+\n"
        "                                     | Executes per-track tasks\n"
        "                                     v\n"
        "+-------------------------------------------------------------------------+\n"
        "|               Audio Processing Engine (audio_processor.py)              |\n"
        "|  * Mono conversion & target sample rate resampling (16 to 48 kHz)       |\n"
        "|  * Phase vocoder pitch shifting (-2 to +2 semitones)                    |\n"
        "|  * Phase vocoder tempo stretching (-10% to +10%)                        |\n"
        "|  * Butterworth 5th-order zero-phase 8 kHz low-pass filtering            |\n"
        "|  * ITU-R BS.1770-4 integrated loudness normalization (-14 LUFS)         |\n"
        "|  * Lossy psychoacoustic encoding via bundled FFmpeg (MP3/AAC)           |\n"
        "+-------------------------------------------------------------------------+"
    )
    add_code_block(doc, arch_diagram)

    # --- SECTION 3 ---
    add_sec_heading("3. Core Features & Implementation Details", level=1)
    
    add_sec_heading("3.1 Step 1: Input Validation & Deterministic Sampling", level=2)
    add_body_paragraph(
        "In the Initialize window, the user configures the source SONICS directory, batch size, class division ratio, "
        "saving destination, and random seed value. The system executes rigorous checks before proceeding:"
    )

    ratio_code = (
        "# Implementation snippet from dataset_manager.py\n"
        "def parse_division_ratio(ratio_str: str, total_tracks: int):\n"
        "    tokens = re.findall(r'\\d+', ratio_str.strip())\n"
        "    if len(tokens) != 2:\n"
        "        raise ValueError('Invalid ratio format! Please enter ratio like \"1 by 1\" or \"1:2\".')\n"
        "    r_real, r_fake = int(tokens[0]), int(tokens[1])\n"
        "    r_sum = r_real + r_fake\n"
        "    \n"
        "    # Enforce integer divisibility to prevent fraction rounding bias\n"
        "    if (total_tracks * r_real) % r_sum != 0 or (total_tracks * r_fake) % r_sum != 0:\n"
        "        raise ValueError('enter ratio which divides the songs in whole numbers')\n"
        "    \n"
        "    real_count = (total_tracks * r_real) // r_sum\n"
        "    fake_count = (total_tracks * r_fake) // r_sum\n"
        "    return real_count, fake_count"
    )
    add_code_block(doc, ratio_code)

    add_body_paragraph(
        "Seeded reproducibility is enforced using an explicit random.Random instance against alphabetically sorted lists "
        "of discovered tracks, ensuring identical results across heterogeneous operating system directory indexing methods:"
    )

    seed_code = (
        "rng = random.Random(random_seed)\n"
        "selected_fake_files = rng.sample(sorted(ds_info['fake_files']), fake_requested)\n"
        "selected_real_files = rng.sample(sorted(ds_info['real_files']), real_requested)\n\n"
        "# Generate synchronous metadata CSV manifestations\n"
        "sub_fake_df = filter_df_by_files(fake_df, selected_fake_files)\n"
        "sub_real_df = filter_df_by_files(real_df, selected_real_files)\n"
        "sub_fake_df.to_csv(os.path.join(saving_dir, 'fake_songs.csv'), index=False)\n"
        "sub_real_df.to_csv(os.path.join(saving_dir, 'real_songs.csv'), index=False)"
    )
    add_code_block(doc, seed_code)

    add_sec_heading("3.2 Step 2: Parametric Acoustic Perturbations", level=2)
    add_body_paragraph(
        "The Perturbation engine processes audio through a pipeline designed to preserve acoustic baseline consistency "
        "(16-bit linear PCM mono) while applying researcher-selected degradations:"
    )

    pert_bullets = [
        ("Resampling: ", "Supports 16 kHz, 22.05 kHz, 44.1 kHz, 48 kHz, or None (defaults to 16 kHz baseline) using bandlimited sinc interpolation via librosa.load(..., mono=True)."),
        ("Pitch Shift (Phase Vocoding): ", "Modifies pitch by -2, -1, +1, or +2 semitones without modifying duration by combining Short-Time Fourier Transform (STFT) phase vocoding time-stretching with bandlimited sinc resampling."),
        ("Tempo Stretch: ", "Scales playback tempo by -10%, -5%, +5%, or +10% without altering pitch using phase vocoder phase angle propagation."),
        ("Butterworth 8 kHz Low-Pass Filter: ", "Simulates bandlimited telephony/sensor transmission using a 5th-order digital Butterworth filter with zero-phase bidirectional filtering (scipy.signal.filtfilt)."),
        ("Loudness Normalization: ", "Standardizes acoustic energy to -14 LUFS according to international broadcast standard ITU-R BS.1770-4 using pyloudnorm."),
        ("Lossy Codec Compression: ", "Encodes intermediate audio to MP3 (128, 192, 320 kbps) or AAC (128 kbps) using bundled imageio-ffmpeg binaries, mimicking streaming compression artifacts.")
    ]
    for b_title, b_desc in pert_bullets:
        bp = doc.add_paragraph(style='List Bullet')
        bp.paragraph_format.space_before = Pt(0)
        bp.paragraph_format.space_after = Pt(3)
        bp.paragraph_format.line_spacing = 1.15
        r1 = bp.add_run(b_title)
        r1.bold = True
        r1.font.name = "Segoe UI"
        r1.font.size = Pt(10.5)
        r1.font.color.rgb = RGBColor(30, 41, 59)
        r2 = bp.add_run(b_desc)
        r2.font.name = "Segoe UI"
        r2.font.size = Pt(10.5)
        r2.font.color.rgb = RGBColor(71, 85, 105)

    add_body_paragraph("Audio processing pipeline implementation snippet:")
    audio_code = (
        "# Implementation snippet from audio_processor.py\n"
        "# 1. Pitch Shift via Phase Vocoder\n"
        "if pitch_steps != 0:\n"
        "    y = librosa.effects.pitch_shift(y, sr=sr, n_steps=pitch_steps)\n\n"
        "# 2. Tempo Stretch via Phase Vocoder\n"
        "if rate_factor != 1.0:\n"
        "    y = librosa.effects.time_stretch(y, rate=rate_factor)\n\n"
        "# 3. Zero-Phase Butterworth 8 kHz Low-Pass\n"
        "if butterworth_on:\n"
        "    cutoff = min(8000.0, (sr / 2.0) - 100.0)\n"
        "    b, a = signal.butter(5, cutoff, btype='low', fs=sr)\n"
        "    y = signal.filtfilt(b, a, y)\n\n"
        "# 4. ITU-R BS.1770-4 LUFS Normalization\n"
        "if lufs_on:\n"
        "    meter = pyln.Meter(sr)\n"
        "    loudness = meter.integrated_loudness(y.reshape(-1, 1))\n"
        "    if not np.isinf(loudness) and not np.isnan(loudness):\n"
        "        y = pyln.normalize.loudness(y.reshape(-1, 1), loudness, -14.0).flatten()"
    )
    add_code_block(doc, audio_code)

    add_sec_heading("3.3 Step 3: Asynchronous Multithreading & Fault Isolation", level=2)
    add_body_paragraph(
        "Heavy audio processing tasks execute within an asynchronous QThread worker. Progress updates, file completion events, "
        "and dynamic time-left estimates are relayed to the GUI through Qt's Signal/Slot mechanism. "
        "Files are written atomically to temporary files (.tmp.wav) before final renaming, ensuring that cancellation requests "
        "or interruptions cannot produce corrupted media artifacts. Furthermore, per-file exception handlers prevent a single "
        "corrupted track from terminating long-running batch operations."
    )

    # --- SECTION 4 ---
    add_sec_heading("4. Software Module Reference Table", level=1)
    add_body_paragraph("Comprehensive inventory of the software architecture modules:")

    table_data = [
        ("Source File", "Primary Entities", "Function & Research Purpose"),
        ("main.py", "main()", "Application entry point; initializes Windows High-DPI scaling policies."),
        ("app_gui.py", "SonicsApp, ConfirmationSummaryDialog", "PySide6 user interface; manages 4-step wizard workflow and dialogs."),
        ("dataset_manager.py", "validate_sonics_directory, parse_division_ratio, select_and_export_subset", "Verifies dataset format, computes ratio math, and extracts seeded subsets."),
        ("audio_processor.py", "process_single_audio_file, get_ffmpeg_binary", "Implements DSP perturbations: phase vocoders, filters, loudness, codecs."),
        ("worker_thread.py", "AudioProcessingWorker (QThread)", "Background thread managing progress emissions, ETA math, and cancellation."),
        ("test_app_workflow.py", "TestSonicsWorkflow (unittest)", "Automated test suite verifying ratio math, directory rules, and DSP output.")
    ]

    t = doc.add_table(rows=len(table_data), cols=3)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False

    col_widths = [Inches(1.5), Inches(2.2), Inches(2.8)]
    for r_idx, row in enumerate(table_data):
        for c_idx, val in enumerate(row):
            cell = t.cell(r_idx, c_idx)
            cell.width = col_widths[c_idx]
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.15
            
            run = p.add_run(val)
            run.font.name = "Segoe UI"
            run.font.size = Pt(9.5)
            
            if r_idx == 0:
                set_cell_background(cell, "1E293B")
                set_cell_margins(cell, top=120, bottom=120, left=120, right=120)
                run.bold = True
                run.font.color.rgb = RGBColor(255, 255, 255)
            else:
                bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
                set_cell_background(cell, bg)
                set_cell_margins(cell, top=80, bottom=80, left=120, right=120)
                run.font.color.rgb = RGBColor(51, 65, 85)
                if c_idx == 0:
                    run.font.name = "Consolas"
                    run.bold = True

    doc.add_paragraph()  # Spacing

    # --- SECTION 5 ---
    add_sec_heading("5. Methodology Excerpt for Research Reports", level=1)
    add_body_paragraph(
        "The following structured text block may be directly incorporated into the Experimental Methodology, "
        "Dataset Preprocessing, or Robustness Evaluation section of academic papers:"
    )

    excerpt_text = (
        "To systematically assess classifier robustness against realistic acoustic distribution shifts, we developed "
        "a dedicated dataset preparation tool for the SONICS benchmark. Subsets of genuine and synthetic songs were sampled "
        "under fixed pseudorandom seeds (S = 42) to ensure experimental reproducibility across trials. Audio tracks were "
        "standardized to single-channel 16-bit PCM before undergoing parametric perturbations: resampling (up to 48 kHz), "
        "phase-vocoder-based pitch shifting (+/-1, +/-2 semitones), phase-vocoder tempo modification (+/-5%, +/-10%), "
        "5th-order Butterworth low-pass filtering (fc = 8 kHz with zero-phase response), ITU-R BS.1770-4 loudness normalization "
        "(-14 LUFS), and psychoacoustic lossy compression (MP3 at 128-320 kbps and AAC at 128 kbps). Complete metadata parity "
        "was preserved by programmatically filtering corresponding ground-truth annotations in tandem with the audio files."
    )
    add_callout(doc, excerpt_text, bold_prefix="Suggested Paper Excerpt:")

    doc.save(filename)
    print(f"[OK] Successfully generated: {filename}")


if __name__ == "__main__":
    generate_documentation_docx()

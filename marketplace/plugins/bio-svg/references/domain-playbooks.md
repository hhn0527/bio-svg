# Bioinformatics Domain Playbooks

Use this reference to infer the biological analysis family before drawing a workflow.
These playbooks are priors, not templates. Repository evidence always wins.

## Reading rule

For each candidate domain, identify:

- primary input artifact types
- shared intermediate artifacts
- final deliverables
- stage families that are actually executed
- optional branches that are documented or wired into the workflow

Do not put a stage on the main spine just because a tool name appears in the repository.
It belongs on the main spine only when the workflow definition, dispatcher, example command,
or documented end-to-end run shows that it executes.

## Bulk RNA-seq

Strong signals:
- FASTQ, BAM, gene counts, transcript abundance, TPM, FPKM
- STAR, HISAT2, Salmon, Kallisto, RSEM, featureCounts, HTSeq
- DESeq2, edgeR, limma-voom, GSEA, pathway enrichment

Typical path:
- reads or BAM
- QC and adapter trimming
- alignment or pseudoalignment
- count or abundance matrix assembly
- normalization and differential analysis
- enrichment, plots, MultiQC, report bundle

Common shared intermediates:
- aligned BAM
- gene count matrix
- transcript or gene abundance matrix

Common deliverables:
- counts, TPM, differential expression tables
- QC reports, volcano plots, heatmaps, enrichment tables

Interpretation traps:
- STAR can be used for genome indexing or alignment; check the actual process.
- Salmon outputs may feed transcript quantification only, not differential testing.
- A notebooks folder may be exploratory and not part of the default pipeline.

## Single-cell RNA-seq

Strong signals:
- matrix.mtx, h5ad, h5seurat, AnnData, Seurat object, loom
- Scanpy, Seurat, Cell Ranger, STARsolo, scVI, Harmony
- UMAP, PCA, Leiden, Louvain, clusters, marker genes, cell type annotation

Typical path:
- FASTQ or count matrix import
- cell and gene QC
- normalization and highly variable gene selection
- scaling, PCA, neighborhood graph
- clustering and embedding
- annotation, marker testing, integration, report figures

Common shared intermediates:
- AnnData or Seurat object
- normalized expression matrix
- cluster labels and embeddings

Common deliverables:
- annotated object, marker tables, cluster plots, cell-type summaries

Interpretation traps:
- A package may provide functions for many scRNA tasks; draw only the documented tutorial or CLI path.
- Integration, trajectory, and cell-cell communication are often optional downstream branches.

## Spatial transcriptomics

Strong signals:
- Visium, Space Ranger, spots, tissue image, coordinates
- Squidpy, stLearn, spatial domains, deconvolution, ligand-receptor near spots

Typical path:
- spatial matrix and tissue image import
- spot QC and normalization
- image or coordinate alignment
- spatial variable genes, neighborhood analysis, domain detection
- deconvolution or interaction analysis
- spatial plots and annotated objects

Common deliverables:
- spatial AnnData or Seurat object
- domain labels, spot annotations, image-overlay figures

Interpretation traps:
- Spatial deconvolution can require an external single-cell reference; show that as an input only when documented.

## Variant calling

Strong signals:
- FASTQ, BAM, CRAM, VCF, gVCF, BED intervals
- BWA, Bowtie2, GATK, Mutect2, HaplotypeCaller, FreeBayes, DeepVariant
- VEP, ANNOVAR, SnpEff, bcftools, VQSR

Typical path:
- reads or aligned BAM
- QC and alignment
- sorting, duplicate marking, indexing
- base recalibration or filtering
- variant calling
- variant filtering and annotation
- VCF, tables, and reports

Common shared intermediates:
- coordinate-sorted BAM or CRAM
- raw VCF or gVCF

Common deliverables:
- final VCF, annotation table, QC metrics, HTML/PDF report

Interpretation traps:
- Germline and somatic workflows have different inputs, pairing logic, filters, and deliverables.
- Reference preparation scripts are setup tasks, not necessarily part of sample execution.

## ATAC-seq and ChIP-seq

Strong signals:
- MACS2/MACS3, peaks, narrowPeak, broadPeak, fragments.tsv
- Bowtie2, BWA, samtools, Picard, deepTools, HOMER, MEME
- bigWig, coverage tracks, motifs, TSS enrichment

Typical path:
- reads
- QC, trimming, alignment
- filtering, duplicate removal, mitochondrial read filtering
- peak calling or fragment generation
- signal track generation
- motif, annotation, differential accessibility, report figures

Common shared intermediates:
- filtered BAM
- peak set or fragment file
- bigWig signal track

Common deliverables:
- peaks, tracks, motif tables, QC plots, annotated regions

Interpretation traps:
- ChIP-seq may have treatment/control pairing; ATAC-seq may have Tn5-specific QC.
- Peak annotation is downstream of peak calling, not a substitute for it.

## Immune repertoire and HLA

Strong signals:
- TCR, BCR, clonotype, VDJ, HLA, KIR
- MiXCR, TRUST4, IgBlast, arcasHLA, OptiType, Polysolver

Typical path:
- reads or BAM
- read extraction or alignment
- clonotype assembly or typing
- abundance and diversity metrics
- sample-level summaries and reports

Common shared intermediates:
- clonotype table
- HLA allele calls

Common deliverables:
- clonotype metrics, repertoire summaries, typing tables

Interpretation traps:
- HLA typing and VDJ repertoire are related but often separate branches.

## Microbiome and metagenomics

Strong signals:
- Kraken, Bracken, MetaPhlAn, HUMAnN, QIIME, DADA2, KneadData
- taxonomy, OTU, ASV, functional profiles, host removal

Typical path:
- reads
- QC and host removal
- taxonomic profiling or ASV inference
- functional profiling or assembly
- abundance normalization
- diversity analysis and reports

Common shared intermediates:
- taxonomy table, ASV/OTU table, functional profile table

Common deliverables:
- abundance tables, diversity metrics, stacked barplots, reports

Interpretation traps:
- Amplicon and shotgun metagenomics have different core paths.

## Proteomics and mass spectrometry

Strong signals:
- mzML, raw mass spec files, peptide spectrum matches, protein groups
- MaxQuant, MSFragger, DIA-NN, OpenMS, Skyline, FragPipe
- FDR, peptide quantification, protein inference

Typical path:
- raw or mzML input
- peak picking or conversion
- database search or spectral library search
- FDR control
- peptide/protein quantification
- differential analysis and report figures

Common shared intermediates:
- PSM table, peptide table, protein group table

Common deliverables:
- quantified protein matrix, differential protein tables, QC reports

Interpretation traps:
- Search database construction may be a setup branch.
- DIA and DDA workflows differ; do not merge them unless the repo does.

## Genome assembly and annotation

Strong signals:
- contigs, scaffolds, assemblies, BUSCO, QUAST, Prokka, Bakta
- SPAdes, Flye, Canu, Shasta, hifiasm, Pilon, Medaka

Typical path:
- short or long reads
- read QC and correction
- assembly
- polishing
- assembly QC
- annotation
- FASTA/GFF/report deliverables

Common shared intermediates:
- draft assembly FASTA
- polished assembly FASTA

Common deliverables:
- assembly FASTA, annotation GFF/GBK, QC reports

Interpretation traps:
- Long-read and short-read assembly have different correction and polishing paths.

## Phylogenetics and comparative genomics

Strong signals:
- multiple sequence alignment, tree, orthologs, pan-genome
- MAFFT, IQ-TREE, RAxML, FastTree, OrthoFinder, Roary

Typical path:
- sequences, genomes, or gene sets
- filtering and ortholog selection
- alignment
- tree inference
- annotation, visualization, report

Common shared intermediates:
- alignment file, orthogroup table, tree file

Common deliverables:
- Newick tree, alignment, ortholog tables, figures

Interpretation traps:
- A tree-building utility can be a side tool inside a larger pipeline.

## Tumor microenvironment and immune profiling

Strong signals:
- TME, immune score, stromal score, deconvolution
- CIBERSORT, quanTIseq, EPIC, ESTIMATE, MCP-counter, BayesPrism
- ligand-receptor analysis, subtype discovery, signature scores

Typical path:
- expression matrix or abundance matrix
- signature or reference preparation
- immune/stromal deconvolution
- score aggregation
- subtype, interaction, or survival analysis
- summary tables and figures

Common shared intermediates:
- normalized expression matrix
- score matrix or deconvolution table

Common deliverables:
- immune score tables, cell-fraction tables, subtype plots, interaction reports

Interpretation traps:
- This workflow often starts from a matrix, not reads.
- Multiple methods may be alternatives; show them as a method family rather than a serial chain.

## Long-read sequencing and isoform analysis

Strong signals:
- ONT, Nanopore, PacBio, HiFi, subreads, pod5, blow5, bam, isoforms
- Minimap2, pbmm2, NGMLR, cuteSV, Sniffles, NanoPlot, pycoQC
- Iso-Seq, TALON, FLAIR, StringTie2 long-read mode, SQANTI

Typical path:
- raw long reads or signal files
- basecalling or demultiplexing when included
- read QC and filtering
- long-read alignment
- isoform reconstruction or structural variant calling
- polishing, annotation, quantification, or reports

Common shared intermediates:
- filtered long reads
- long-read BAM
- transcript isoform catalog
- structural variant VCF

Common deliverables:
- isoform GTF/GFF, transcript abundance, SV calls, read QC reports

Interpretation traps:
- Basecalling may be upstream setup if the repo starts from FASTQ.
- Long-read RNA and long-read DNA have different downstream goals; use outputs to decide.

## DNA methylation and epigenetic modification

Strong signals:
- bisulfite sequencing, WGBS, RRBS, methylation calls, CpG, DMR
- Bismark, BS-Seeker, methylKit, DSS, MethPipe
- Nanopolish, f5c, modkit, m6A, 5mC, modified bases

Typical path:
- reads or signal files
- QC and trimming
- bisulfite or long-read alignment
- methylation/modification calling
- smoothing, aggregation, or DMR testing
- tracks, methylation tables, reports

Common shared intermediates:
- methylation call table
- CpG coverage matrix
- bedGraph/bigWig methylation tracks

Common deliverables:
- DMR tables, methylation matrices, browser tracks, QC reports

Interpretation traps:
- Bisulfite and nanopore modification workflows share methylation words but use different tools and inputs.
- Coverage filtering is usually between calling and DMR analysis.

## GWAS, QTL, and population genetics

Strong signals:
- PLINK, BGEN, VCF, genotype matrix, phenotype table, covariates
- SAIGE, REGENIE, GEMMA, GCTA, EMMAX, QTLtools, tensorQTL
- PCA, kinship, association, Manhattan plot, QQ plot

Typical path:
- genotype and phenotype import
- sample/variant QC
- population structure or kinship estimation
- association or QTL testing
- fine mapping, annotation, or colocalization
- summary statistics and plots

Common shared intermediates:
- filtered genotype set
- covariate table
- summary statistics

Common deliverables:
- association tables, Manhattan/QQ plots, credible sets, annotated loci

Interpretation traps:
- PCA can be population correction rather than downstream visualization.
- Imputation and reference panel preparation are often setup branches.

## CRISPR screen analysis

Strong signals:
- sgRNA, guide counts, CRISPR screen, MAGeCK, BAGEL, drugZ, casTLE
- count tables, library design, negative controls, essential genes

Typical path:
- raw reads or guide count matrix
- guide counting and QC
- normalization
- gene-level aggregation
- enrichment/depletion testing
- hit tables and QC plots

Common shared intermediates:
- guide count matrix
- normalized guide abundance
- gene-level score table

Common deliverables:
- ranked genes, positive/negative selection hits, QC reports

Interpretation traps:
- Library design and guide annotation are reference inputs, not sample processing unless generated by the workflow.

## Hi-C and 3D genome analysis

Strong signals:
- Hi-C, pairs, contact matrix, cool, mcool, hic, loops, TADs, compartments
- Juicer, cooler, pairtools, HiC-Pro, FitHiC, Mustache, cooltools

Typical path:
- reads
- alignment and pair generation
- filtering and deduplication
- contact matrix construction
- normalization/balancing
- loop, TAD, compartment, or differential contact analysis
- matrix files and visualization tracks

Common shared intermediates:
- pairs file
- contact matrix
- balanced matrix

Common deliverables:
- .cool/.mcool/.hic matrices, loop/TAD tables, compartment tracks, reports

Interpretation traps:
- Contact map generation and downstream 3D genome interpretation are separate stages.

## Multi-omics integration

Strong signals:
- matched RNA, mutation, CNV, methylation, proteomics, ATAC, clinical metadata
- MOFA, mixOmics, iCluster, SNF, MultiAssayExperiment, MuData
- integration, latent factors, subtypes, survival, pathway scores

Typical path:
- modality-specific matrices
- sample harmonization
- normalization and feature filtering per modality
- integration or latent factor modeling
- subtype, association, survival, or pathway analysis
- integrated reports and figures

Common shared intermediates:
- harmonized sample manifest
- per-modality matrices
- integrated latent representation

Common deliverables:
- integrated factor tables, subtype assignments, association reports, multi-panel figures

Interpretation traps:
- Do not draw upstream raw-data processing for every modality unless the repo actually performs it.
- Many integration repos start from processed matrices.

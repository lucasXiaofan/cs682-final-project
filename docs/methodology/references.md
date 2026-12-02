# References

**Test-set design and statistics**
- Barnett, van der Pols, Dobson. *Regression to the mean: what it is and how to deal with it.* Int. J. Epidemiology 34(1), 2005. https://pubmed.ncbi.nlm.nih.gov/15333621/
- Le Bras et al. *Adversarial Filters of Dataset Biases (AFLite).* ICML 2020. https://arxiv.org/abs/2002.04108
- Phang, Chen, Huang, Bowman. *Adversarially Constructed Evaluation Sets Are More Challenging, but May Not Be Fair.* DADC Workshop 2022. https://arxiv.org/abs/2111.08181
- Miller. *Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations.* 2024. https://arxiv.org/abs/2411.00640
- Dietterich. *Approximate Statistical Tests for Comparing Supervised Classification Learning Algorithms.* Neural Computation 10(7), 1998. https://web.engr.oregonstate.edu/~tgd/publications/dietterich-approximate-statistical-tests-nc1998.pdf
- Heineman et al. *Signal and Noise: A Framework for Reducing Uncertainty in Language Model Evaluation.* NeurIPS 2025. https://arxiv.org/abs/2508.13144
- Patil et al. *The Berkeley Function Calling Leaderboard (BFCL).* ICML 2025. https://github.com/ShishirPatil/gorilla

- Gardner et al. *Evaluating Models' Local Decision Boundaries via Contrast Sets.* Findings of EMNLP 2020. https://arxiv.org/abs/2004.02709
- Cochran. *Sampling Techniques*, 3rd ed. Wiley, 1977 (stratified estimator, Neyman allocation n_h ∝ N_h·S_h).
- McNemar. *Note on the sampling error of the difference between correlated proportions or percentages.* Psychometrika 12, 1947.
- Kossen, Farquhar, Gal, Rainforth. *Active Testing: Sample-Efficient Model Evaluation.* ICML 2021. https://arxiv.org/abs/2103.05331
- Maia Polo et al. *tinyBenchmarks: evaluating LLMs with fewer examples.* ICML 2024. https://arxiv.org/abs/2402.14992
- Dwork, Feldman, Hardt, Pitassi, Reingold, Roth. *The reusable holdout: Preserving validity in adaptive data analysis.* Science 349, 2015. https://arxiv.org/abs/1506.02629
- Recht, Roelofs, Schmidt, Shankar. *Do ImageNet Classifiers Generalize to ImageNet?* ICML 2019. https://arxiv.org/abs/1902.10811
- Wu, Ribeiro, Heer, Weld. *Errudite: Scalable, Reproducible, and Testable Error Analysis.* ACL 2019. https://aclanthology.org/P19-1073/
- Ribeiro, Wu, Guestrin, Singh. *Beyond Accuracy: Behavioral Testing of NLP Models with CheckList.* ACL 2020. https://arxiv.org/abs/2005.04118
- Brown et al. *Language Models are Few-Shot Learners* (13-gram contamination analysis). NeurIPS 2020. https://arxiv.org/abs/2005.14165
- Yang, Chiang, Zheng, Gonzalez, Stoica. *Rethinking Benchmark and Contamination for Language Models with Rephrased Samples.* 2023. https://arxiv.org/abs/2311.04850

**Regression in model updates (negative flips)**
- Yan et al. *Positive-Congruent Training: Towards Regression-Free Model Updates* (negative flip rate, focal distillation). CVPR 2021. https://arxiv.org/abs/2011.09161
- Xie et al. *Regression Bugs Are In Your Model! Measuring, Reducing and Analyzing Regressions In NLP Model Updates.* ACL 2021. https://arxiv.org/abs/2105.03048
- Echterhoff et al. *MUSCLE: A Model Update Strategy for Compatible LLM Evolution.* Findings of EMNLP 2024. https://arxiv.org/abs/2407.09435

**Data size and selection**
- Zhou et al. *LIMA: Less Is More for Alignment.* NeurIPS 2023. https://arxiv.org/abs/2305.11206
- Muennighoff et al. *s1: Simple test-time scaling.* EMNLP 2025. https://arxiv.org/abs/2501.19393
- Ye et al. *LIMO: Less is More for Reasoning.* COLM 2025. https://arxiv.org/abs/2502.03387
- Lee et al. *LLM2LLM: Boosting LLMs with Novel Iterative Data Enhancement.* Findings of ACL 2024. https://arxiv.org/abs/2403.15042
- Dong et al. *How Abilities in Large Language Models are Affected by Supervised Fine-tuning Data Composition.* ACL 2024. https://arxiv.org/abs/2310.05492
- He, Ribeiro, Khani. *Targeted Data Generation: Finding and Fixing Model Weaknesses.* ACL 2023. https://arxiv.org/abs/2305.17804
- Jiang et al. *Lion: Adversarial Distillation of Proprietary Large Language Models.* EMNLP 2023. https://arxiv.org/abs/2305.12870
- Yu et al. *DAPO: An Open-Source LLM Reinforcement Learning System at Scale* (dynamic sampling drops all-correct / all-wrong prompts). 2025. https://arxiv.org/abs/2503.14476

**Tool-use data and agents**
- Liu et al. *APIGen: Automated Pipeline for Generating Verifiable and Diverse Function-Calling Datasets.* NeurIPS 2024 D&B. https://arxiv.org/abs/2406.18518
- Liu et al. *ToolACE: Winning the Points of LLM Function Calling.* ICLR 2025. https://arxiv.org/abs/2409.00920
- Lin et al. *Hammer: Robust Function-Calling for On-Device Language Models via Function Masking.* ICLR 2025. https://arxiv.org/abs/2410.04587
- Ross, Mahabaleshwarkar, Suhara. *When2Call: When (not) to Call Tools.* NAACL 2025. https://arxiv.org/abs/2504.18851
- Chen et al. *FireAct: Toward Language Agent Fine-tuning.* 2023. https://arxiv.org/abs/2310.05915
- Zeng et al. *AgentTuning: Enabling Generalized Agent Abilities for LLMs.* Findings of ACL 2024. https://arxiv.org/abs/2310.12823
- *BalanceSFT: Improving LLM Function Calling with Balanced ... (reasoning vs. call tokens in the SFT loss).* 2025. https://arxiv.org/abs/2505.20192

**Reasoning distillation and fine-tuning**
- Hsieh et al. *Distilling Step-by-Step!* Findings of ACL 2023. https://arxiv.org/abs/2305.02301
- Li et al. *Small Models Struggle to Learn from Strong Reasoners* (learnability gap, Mix Distillation). Findings of ACL 2025. https://arxiv.org/abs/2502.12143
- *MiCoTA: Bridging the Learnability Gap with Intermediate CoT and Teacher Assistants.* 2025. https://arxiv.org/abs/2507.01887
- Zelikman et al. *STaR: Bootstrapping Reasoning With Reasoning.* NeurIPS 2022. https://arxiv.org/abs/2203.14465
- Yuan et al. *Scaling Relationship on Learning Mathematical Reasoning with Large Language Models* (rejection-sampling fine-tuning, RFT). 2023. https://arxiv.org/abs/2308.01825
- Yang et al. *Self-Distillation Bridges Distribution Gap in Language Model Fine-Tuning* (SDFT). ACL 2024. https://arxiv.org/abs/2402.13669
- Huang et al. *Mitigating Catastrophic Forgetting in Large Language Models with Self-Synthesized Rehearsal.* ACL 2024. https://arxiv.org/abs/2403.01244
- Biderman et al. *LoRA Learns Less and Forgets Less.* TMLR 2024. https://arxiv.org/abs/2405.09673
- Dodge et al. *Fine-Tuning Pretrained Language Models: Weight Initializations, Data Orders, and Early Stopping.* 2020. https://arxiv.org/abs/2002.06305

**Distillation recipe (02)**
- Gupta et al. *Selective Self-to-Supervised Fine-Tuning for Generalization in Large Language Models* (S3FT). Findings of NAACL 2025. https://aclanthology.org/2025.findings-naacl.349
- Scialom, Chakrabarty, Muresan. *Fine-tuned Language Models are Continual Learners* (1% rehearsal). EMNLP 2022. https://aclanthology.org/2022.emnlp-main.410
- Tong et al. *DART-Math: Difficulty-Aware Rejection Tuning for Mathematical Problem-Solving.* NeurIPS 2024. https://arxiv.org/abs/2407.13690
- Foster, Sims, Forkel, Foerster. *LILO: Learning to Reason at the Frontier of Learnability.* NeurIPS 2025. https://arxiv.org/abs/2502.12272
- Agarwal et al. *On-Policy Distillation of Language Models: Learning from Self-Generated Mistakes* (GKD). ICLR 2024. https://arxiv.org/abs/2306.13649
- Qwen Team. *Qwen3 Technical Report* (thinking-mode fusion: thinking and non-thinking SFT data in one model). 2025. https://arxiv.org/abs/2505.09388

**Found for the contrastive-skill plan (2026-12-02, quick search; see `docs/plan/2026-12-02_contrastive_skill_plan.md` §7)**
- Qian et al. *SMART: Self-Aware Agent for Tool Overuse Mitigation.* Findings of ACL 2025. https://arxiv.org/abs/2502.11435
- *Alignment for Efficient Tool Calling of Large Language Models.* EMNLP 2025. https://aclanthology.org/anthology-files/pdf/emnlp/2025.emnlp-main.898.pdf
- *RADAR / SMARTER* (redundant teacher calls distilled into students). IJCAI 2026. https://www.ijcai.org/proceedings/2026/0670.pdf
- *LoopTool: Closing the Data–Training Loop for Robust LLM Tool Calls* (error-driven data expansion). ACL 2026. https://arxiv.org/pdf/2511.09148
- *FUSE* (failure-driven SFT data for function calling). REALM 2026. https://aclanthology.org/2026.realm-1.13/
- *PaDA-Agent* (failure-pattern data augmentation for small models). https://ar5iv.labs.arxiv.org/html/2510.18143
- *STAR: Similarity-guided Teacher-Assisted Refinement for Super-Tiny Function Calling Models.* ICLR 2026. https://arxiv.org/pdf/2602.03022
- Qian et al. *ToolRL: Reward is All Tool Learning Needs.* 2025. https://arxiv.org/html/2504.13958
- *SFT or RL for Tool-Calling Agents? A Controlled Study Across Data, Method, and Scale.* NeurIPS 2026. https://arxiv.org/pdf/2609.17848

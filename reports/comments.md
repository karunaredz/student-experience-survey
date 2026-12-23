# Comments

*All data in this repository are simulated. "The University" is a simulated institution; see [docs/simulation.md](../docs/simulation.md).*

1,701 respondents left a comment. Two questions: what do they write about, and how do they feel?

## Topics

Comments are lower-cased, stop words removed and words stemmed, so that "lecture", "lectures" and "lecturers" count as one term. Topics come from non-negative matrix factorisation of the TF-IDF matrix (Lee and Seung, 1999).

**Choosing the number of topics.** Each k from 4 to 10 is refitted on 20 random 80% subsets of the comments; stability is the average overlap of matched topics' top terms (Greene et al., 2014). Topic coherence (NPMI) is shown too. The rule: the largest k whose stability is within 0.05 of the best, since a topic split in two can be merged by a reader but two topics merged into one cannot be separated.

| k | stability | npmi | chosen | agreement with truth (ARI) |
| ---: | ---: | ---: | ---: | ---: |
| 4 | 0.875 | 0.129 | False | 0.577 |
| 5 | 0.867 | 0.124 | False | 0.553 |
| 6 | 0.815 | 0.107 | False | 0.607 |
| 7 | 0.863 | 0.106 | False | 0.617 |
| 8 | 0.864 | 0.109 | True | 0.579 |
| 9 | 0.797 | 0.082 | False | 0.538 |
| 10 | 0.818 | 0.080 | False | 0.516 |

The rule chose k = 8. The last column uses the true labels, which played no part in the choice. It shows that no criterion would have found the true number of topics (7) for certain, and that nearby choices recover the topics about equally well. Choosing k is a judgement, and the table makes it a visible one.

| name | top_words | comments | main_true_topic | purity |
| :--- | :--- | ---: | :--- | ---: |
| help, support, advisers | help, support, advis, servic, ask, repli, student, counsel | 210 | support | 97% |
| workload, leaves, time | workload, leav, time, week, deadlin, read, assess, fine | 312 | workload | 97% |
| feel, belong, outside | feel, belong, outsid, communiti, welcom, day, class, real | 188 | belonging | 92% |
| online, learning, platform | onlin, learn, platform, page, class, set, miss, use | 178 | online | 69% |
| campus, labs, facilities | campus, lab, facil, space, excel, comput, wifi, park | 206 | facilities | 77% |
| lectures, teaching, follow | lectur, teach, follow, explain, content, easi, great, staff | 208 | teaching | 85% |
| assignments, marking, feedback | assign, mark, feedback, clear, need, came, number, exam | 206 | assessment | 65% |
| friends, study, make | friend, studi, make, new, hard, student, meet, peopl | 193 | belonging | 61% |

Overall purity is 82%: that share of comments sit in a topic whose majority true topic is their own. Belonging splits into two topics, one about community and welcome and one about friends. Most errors are comments that mix two topics.

## Weighted topic prevalence

Commenters are not a random subset of respondents, so topic shares are estimated with the survey weights, among those who commented.

![Topics](figures/topics.png)

| topic | Domestic | Full-time | International | Part-time |
| :--- | ---: | ---: | ---: | ---: |
| assignments, marking, feedback | 11.6% | 12.0% | 13.5% | 11.6% |
| campus, labs, facilities | 11.6% | 11.6% | 12.0% | 12.0% |
| feel, belong, outside | 10.6% | 10.0% | 9.4% | 11.9% |
| friends, study, make | 10.0% | 11.4% | 14.9% | 9.1% |
| help, support, advisers | 13.6% | 12.0% | 8.2% | 14.9% |
| lectures, teaching, follow | 12.8% | 11.9% | 13.7% | 17.0% |
| online, learning, platform | 10.6% | 11.1% | 10.8% | 8.9% |
| workload, leaves, time | 19.3% | 20.1% | 17.5% | 14.7% |

## Sentiment

Two measures are compared:

- **Lexicon**: VADER, a rule-based scorer for short informal text (Hutto and Gilbert, 2014).
- **Survey-trained**: a logistic regression on the comment text, trained to predict whether the student agreed they were satisfied overall. Predictions are cross-fitted over five folds, so no comment is scored by a model that saw its own rating.

| method | auc_true_tone | auc_true_tone_single_topic | accuracy_at_zero | spearman_with_overall | spearman_p |
| :--- | ---: | ---: | ---: | ---: | ---: |
| lexicon | 0.681 | 0.702 | 0.590 | 0.134 | 3.1e-08 |
| survey | 0.887 | 0.910 | 0.700 | 0.240 | 8.8e-24 |

Against the true tone of each comment, the survey-trained score reaches an AUC of 0.89, against 0.68 for the lexicon. A general lexicon misses how students express problems ("the workload all falls due in the same week" has no negative word in it). The survey's own ratings are a free source of labels, and using them is the better default for survey comments.

![Sentiment by rating](figures/sentiment_by_rating.png)

The weighted mean sentiment among commenters, on the measure used, is +0.254 (95% CI +0.238 to +0.270).

## Limits

Simulated comments are cleaner than real ones: no spelling errors, sarcasm, other languages or very long answers. On real comments, expect lower purity and use the same checks, with a hand-coded sample of a few hundred comments standing in for the true labels.


import unittest
from unittest.mock import patch
from dondream_api.services import conversation


class SuggestionGuards(unittest.TestCase):
    def test_missing_basis_extra_fields_and_inconsistent_numbers_are_dropped(self):
        question = dict(field='age', prompt='나이', canSkip=False)
        catalog = [dict(id='age-benefit', rules=[dict(field='age', label='나이', value=[19,34])])]
        base = dict(label='23세', text='만 23세예요.', answerValue=23, basisIds=['age-benefit:rule:0'])
        candidates = [{**base, 'basisIds': []}, {**base, 'text':'23세 또는 30세'},
                      {**base, 'label':'99세'}, {**base, 'url':'https://evil.test'},
                      {**base, 'text':'23세 지원 가능 https://evil.test'}, base]
        with patch.object(conversation, 'invoke_explainer', return_value={'suggestions':candidates}):
            self.assertEqual(conversation._suggested_replies(question,catalog), [dict(label=base['label'],text=base['text'])])

    def test_negated_enum_and_expired_budget(self):
        self.assertFalse(conversation._answer_value_matches_text('citizenship','KR','한국 국적이 아니에요'))
        self.assertFalse(conversation._answer_value_matches_text('housing','withParents','부모님과 살지 않아요'))
        with patch.object(conversation, 'invoke_explainer') as invoke:
            self.assertEqual(conversation._suggested_replies(dict(field='age'),[],0), [])
            invoke.assert_not_called()
        with self.assertRaises(TimeoutError):
            conversation._model_timeout(0)

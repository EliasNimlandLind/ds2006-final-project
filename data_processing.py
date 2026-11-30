import pandas

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder, OrdinalEncoder

from utility import read_content_from_json_file


class DataProcessor:
    def __init__(self):
        self.raw_dataframe = pandas.DataFrame()
        self.features = []

        self.min_max_scaler = MinMaxScaler()

    def get_ordinal_values(self) -> list[str]:
        json_data = read_content_from_json_file("categorical_feature_definitions")
    
        categories = json_data["ordinalValues"][0]["categories"]
        features = json_data["ordinalValues"][1]["features"]
        ordinal_values = [categories, features]
        
        return ordinal_values

    def get_nominal_vales(self) -> list[str]:
        json_data = read_content_from_json_file("categorical_feature_definitions")
        nominal_values = json_data["nominalValues"]
        
        return nominal_values

    # "remainder=passthrough" is included to avoid encoding numerical values. 
    # However, an error occurs if only numerical values are present, which is solved by passing the value error in fit_transform.
    def fit_transform(self, raw_features: pandas.DataFrame):
            self.features = raw_features.columns.tolist()

            categories, all_ordinal_features = self.get_ordinal_values()
            all_nominal_features = self.get_nominal_vales()

            ordinal_features_in_dataset = []
            for current_ordinal_feature in all_ordinal_features:
                if current_ordinal_feature in raw_features.columns:
                    ordinal_features_in_dataset.append(current_ordinal_feature)

            nominal_features_in_dataset = []
            for current_nominal_feature in all_nominal_features:
                if current_nominal_feature in raw_features.columns:
                    nominal_features_in_dataset.append(current_nominal_feature)
            
            transformers = []
            if ordinal_features_in_dataset:
                for feature in all_ordinal_features:
                    feature_index = ordinal_features_in_dataset.index(feature)
                    ordinal_features_in_dataset.append(categories[feature_index])
                

                transformers.append(
                    (
                        "ordinal",
                        OrdinalEncoder(categories=categories),
                        ordinal_features_in_dataset,
                    )
                )

            if nominal_features_in_dataset:
                transformers.append(
                    (
                        "nominal",
                        OneHotEncoder(
                            sparse_output=False,
                            handle_unknown="ignore",
                        ),
                        nominal_features_in_dataset,
                    )
                )

            self.transformer = ColumnTransformer(
                transformers=transformers,
                remainder="passthrough",
            ).set_output(transform="pandas")

            processed_features = self.transformer.fit_transform(raw_features)

            return pandas.DataFrame(
                self.min_max_scaler.fit_transform(processed_features),
                columns=processed_features.columns,
                index=raw_features.index,
            )

    def get_transformed_normalized_and_encoded_dataframe(self, raw_dataframe: pandas.DataFrame):
        features = raw_dataframe[self.features]
        encoded_features = self.transformer.transform(features)

        return pandas.DataFrame(
            self.min_max_scaler.transform(encoded_features)
        )

    def get_fitted_normalized_and_encoded_dataframe(self):
        target_name = self.get_last_column_of_dataframe(self.raw_dataframe)

        features = self.raw_dataframe.drop(columns=[target_name])
        target = self.raw_dataframe[[target_name]]

        return pandas.concat(
            [self.fit_transform(features), target],
            axis=1,
        )

    def get_last_column_as_a_separate_dataframe(self, dataframe: pandas.DataFrame):
        return dataframe[self.get_last_column_of_dataframe(dataframe)]

    def get_last_column_of_dataframe(self, dataframe: pandas.DataFrame):
        """
        This can be used to get the classes, if these are contained in the last column.
        """
        return dataframe.columns[-1]